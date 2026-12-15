#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_RULES_DIR="$SCRIPT_DIR/rules"
SOURCE_AGENTS_FILE="$SOURCE_RULES_DIR/baseline.md"
SOURCE_REFERENCES_DIR="$SOURCE_RULES_DIR/references"
SOURCE_CODEX_CONFIG_FILE="$SCRIPT_DIR/configs/codex/config.toml"
CODEX_CONFIG_MERGE_SCRIPT="$SCRIPT_DIR/scripts/merge_codex_config.py"
SOURCE_OPENCODE_CONFIG_FILE="$SCRIPT_DIR/configs/opencode/opencode.jsonc"
OPENCODE_CONFIG_MERGE_SCRIPT="$SCRIPT_DIR/scripts/merge_opencode_config.py"
SOURCE_ANTIGRAVITY_CONFIG_FILE="$SCRIPT_DIR/configs/antigravity/config.jsonc"
SOURCE_ANTIGRAVITY_MCP_CONFIG_FILE="$SCRIPT_DIR/configs/antigravity/mcp_config.jsonc"
ANTIGRAVITY_CONFIG_MERGE_SCRIPT="$SCRIPT_DIR/scripts/merge_antigravity_config.py"
SOURCE_SKILLS_DIR="$SCRIPT_DIR/skills"
SOURCE_GENERAL_SKILLS_DIR="$SOURCE_SKILLS_DIR/general"
SOURCE_CODEX_SKILLS_DIR="$SOURCE_SKILLS_DIR/codex"
SOURCE_ANTIGRAVITY_SKILLS_DIR="$SOURCE_SKILLS_DIR/antigravity"
SOURCE_SHARED_SKILLS_DIR="$SOURCE_SKILLS_DIR/_shared"
SKILL_TARGETS=(codex antigravity opencode dsh workbuddy zcode qoder-cn)
CODEX_ROOT="${CODEX_ROOT:-$HOME/.codex}"
WORKBUDDY_ROOT="${WORKBUDDY_ROOT:-$HOME/.workbuddy}"
OPENCODE_ROOT="${OPENCODE_ROOT:-$HOME/.config/opencode}"
ZCODE_ROOT="${ZCODE_ROOT:-$HOME/.zcode}"
QODER_CN_ROOT="${QODER_CN_ROOT:-$HOME/.qoder-cn}"
ANTIGRAVITY_ROOT="${ANTIGRAVITY_ROOT:-$HOME/.gemini/config}"
EXIT_SENTINEL="__SYNC_AGENTS_EXIT__"
ALL_SKILLS_SENTINEL="__SYNC_AGENTS_ALL_SKILLS__"
ALL_TARGETS_SENTINEL="__SYNC_AGENTS_ALL_TARGETS__"

require_command() {
    local command_name="$1"

    if ! command_exists "$command_name"; then
        echo "$command_name is required but not installed" >&2
        exit 1
    fi
}

require_file() {
    local file_path="$1"
    local description="$2"

    if [[ ! -f "$file_path" ]]; then
        echo "$description not found: $file_path" >&2
        exit 1
    fi
}

require_dir() {
    local dir_path="$1"
    local description="$2"

    if [[ ! -d "$dir_path" ]]; then
        echo "$description not found: $dir_path" >&2
        exit 1
    fi
}

command_exists() {
    local command_name="$1"

    command -v "$command_name" >/dev/null 2>&1
}

sha256_file() {
    local file_path="$1"

    if command_exists sha256sum; then
        sha256sum "$file_path" | awk '{print $1}'
        return 0
    fi

    if command_exists shasum; then
        shasum -a 256 "$file_path" | awk '{print $1}'
        return 0
    fi

    if command_exists openssl; then
        openssl dgst -sha256 -r "$file_path" | awk '{print $1}'
        return 0
    fi

    echo "A SHA-256 tool is required but not installed (tried: sha256sum, shasum, openssl)" >&2
    exit 1
}

trim_spaces() {
    local value="$1"

    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    printf '%s\n' "$value"
}

abort_closed_input() {
    echo "Standard input is closed (EOF); aborting." >&2
    exit 1
}

verify_file_copy() {
    local source_path="$1"
    local dest_path="$2"
    local source_hash=""
    local dest_hash=""

    source_hash="$(sha256_file "$source_path")"
    dest_hash="$(sha256_file "$dest_path")"

    if [[ "$source_hash" != "$dest_hash" ]]; then
        echo "sha256 verification failed for $dest_path" >&2
        exit 1
    fi
}

assert_safe_directory_dest() {
    local dest_path="$1"

    if [[ -z "$dest_path" || "$dest_path" == "/" || "$dest_path" == "$HOME" ]]; then
        echo "Refusing to replace unsafe directory path: $dest_path" >&2
        exit 1
    fi
}

sync_path() {
    local source_path="$1"
    local dest_path="$2"
    local dest_parent=""
    local base_name=""
    local staging_path=""

    dest_parent="$(dirname "$dest_path")"
    mkdir -p "$dest_parent"

    if [[ -f "$source_path" ]]; then
        install -m 0644 "$source_path" "$dest_path"
        verify_file_copy "$source_path" "$dest_path"
        echo "Synced file -> $dest_path"
        return 0
    fi

    if [[ ! -d "$source_path" ]]; then
        echo "Unsupported source path: $source_path" >&2
        exit 1
    fi

    assert_safe_directory_dest "$dest_path"
    base_name="$(basename "$dest_path")"
    staging_path="$(mktemp -d "$dest_parent/.${base_name}.XXXXXX")"
    cp -R "$source_path"/. "$staging_path"/
    rm -rf "$dest_path"
    mv "$staging_path" "$dest_path"

    if ! diff -qr "$source_path" "$dest_path" >/dev/null; then
        echo "directory verification failed for $dest_path" >&2
        exit 1
    fi

    echo "Synced directory -> $dest_path"
}

choose_content() {
    echo "Select content to sync:" >&2
    local content=""

    while true; do
        echo "1) rules" >&2
        echo "2) skills" >&2
        echo "3) config" >&2
        echo "4) exit" >&2
        if ! read -r -p "#? " content; then
            abort_closed_input
        fi
        content="$(trim_spaces "$content")"

        case "$content" in
            1|rules)
                printf '%s\n' "rules"
                return 0
                ;;
            2|skills)
                printf '%s\n' "skills"
                return 0
                ;;
            3|config|codex-config|opencode-config)
                printf '%s\n' "config"
                return 0
                ;;
            4|exit)
                printf '%s\n' "$EXIT_SENTINEL"
                return 0
                ;;
            *)
                echo "Invalid selection, try again." >&2
                ;;
        esac
    done
}

choose_rules_target() {
    echo "Select rules target:" >&2
    local target=""

    while true; do
        echo "1) codex -> AGENTS.md + references" >&2
        echo "2) antigravity -> AGENTS.md + references" >&2
        echo "3) opencode -> AGENTS.md + references" >&2
        echo "4) dsh -> AGENTS.md + references (DeepSeek Harness)" >&2
        echo "5) workbuddy -> AGENTS.md + references" >&2
        echo "6) zcode -> AGENTS.md + references" >&2
        echo "7) qoder-cn -> AGENTS.md + references" >&2
        echo "8) all -> sync all rules targets" >&2
        echo "9) exit" >&2
        if ! read -r -p "#? " target; then
            abort_closed_input
        fi
        target="$(trim_spaces "$target")"

        case "$target" in
            1|codex)
                printf '%s\n' "codex"
                return 0
                ;;
            2|antigravity|agy)
                printf '%s\n' "antigravity"
                return 0
                ;;
            3|opencode)
                printf '%s\n' "opencode"
                return 0
                ;;
            4|dsh|deepseek|deepseek-harness)
                printf '%s\n' "dsh"
                return 0
                ;;
            5|workbuddy)
                printf '%s\n' "workbuddy"
                return 0
                ;;
            6|zcode)
                printf '%s\n' "zcode"
                return 0
                ;;
            7|qoder-cn)
                printf '%s\n' "qoder-cn"
                return 0
                ;;
            8|all)
                printf '%s\n' "$ALL_TARGETS_SENTINEL"
                return 0
                ;;
            9|exit)
                printf '%s\n' "$EXIT_SENTINEL"
                return 0
                ;;
            *)
                echo "Invalid selection, try again." >&2
                ;;
        esac
    done
}

choose_config_target() {
    echo "Select config target:" >&2
    local target=""

    while true; do
        echo "1) codex -> config.toml" >&2
        echo "2) opencode -> opencode.jsonc" >&2
        echo "3) antigravity -> config.json + mcp_config.json" >&2
        echo "4) exit" >&2
        if ! read -r -p "#? " target; then
            abort_closed_input
        fi
        target="$(trim_spaces "$target")"

        case "$target" in
            1|codex)
                printf '%s\n' "codex"
                return 0
                ;;
            2|opencode)
                printf '%s\n' "opencode"
                return 0
                ;;
            3|antigravity)
                printf '%s\n' "antigravity"
                return 0
                ;;
            4|exit)
                printf '%s\n' "$EXIT_SENTINEL"
                return 0
                ;;
            *)
                echo "Invalid selection, try again." >&2
                ;;
        esac
    done
}

choose_skill_target() {
    echo "Select target assistant:" >&2
    # Keep Bash's select menu in a single column.
    local COLUMNS=1
    local target=""

    select target in "${SKILL_TARGETS[@]}" "all" "exit"; do
        case "$target" in
            "")
                echo "Invalid selection, try again." >&2
                ;;
            "all")
                printf '%s\n' "$ALL_TARGETS_SENTINEL"
                return 0
                ;;
            "exit")
                printf '%s\n' "$EXIT_SENTINEL"
                return 0
                ;;
            *)
                printf '%s\n' "$target"
                return 0
                ;;
        esac
    done

    abort_closed_input
}

resolve_skill_target_root() {
    local target="$1"

    case "$target" in
        codex)
            validated_root "$CODEX_ROOT" "CODEX_ROOT"
            ;;
        workbuddy)
            validated_root "$WORKBUDDY_ROOT" "WORKBUDDY_ROOT"
            ;;
        opencode)
            validated_root "$OPENCODE_ROOT" "OPENCODE_ROOT"
            ;;
        zcode)
            validated_root "$ZCODE_ROOT" "ZCODE_ROOT"
            ;;
        qoder-cn)
            validated_root "$QODER_CN_ROOT" "QODER_CN_ROOT"
            ;;
        dsh)
            printf '%s\n' "$HOME/.dsh"
            ;;
        antigravity)
            validated_root "$ANTIGRAVITY_ROOT" "ANTIGRAVITY_ROOT"
            ;;
        *)
            echo "Unsupported target assistant: $target" >&2
            exit 1
            ;;
    esac
}

discover_compatible_skills() {
    local selected_target="$1"
    local skill_name=""
    local -a skill_roots=("$SOURCE_GENERAL_SKILLS_DIR")
    local target_skills_dir=""
    local skill_directories=""
    local skill_dir=""

    require_dir "$SOURCE_GENERAL_SKILLS_DIR" "General skills source directory"
    if [[ "$selected_target" == "codex" && -d "$SOURCE_CODEX_SKILLS_DIR" ]]; then
        target_skills_dir="$SOURCE_CODEX_SKILLS_DIR"
    elif [[ "$selected_target" == "antigravity" && -d "$SOURCE_ANTIGRAVITY_SKILLS_DIR" ]]; then
        target_skills_dir="$SOURCE_ANTIGRAVITY_SKILLS_DIR"
    fi
    if [[ -n "$target_skills_dir" ]]; then
        skill_roots+=("$target_skills_dir")
    fi

    skill_directories="$(find "${skill_roots[@]}" -mindepth 1 -maxdepth 1 -type d)" || return 1
    # Keep the old menu order by sorting on the skill name while carrying its source path.
    while IFS= read -r skill_dir; do
        if [[ ! -f "$skill_dir/SKILL.md" ]]; then
            continue
        fi
        skill_name="${skill_dir##*/}"
        if [[ -n "$target_skills_dir" &&
            "${skill_dir%/*}" == "$target_skills_dir" &&
            -f "$SOURCE_GENERAL_SKILLS_DIR/$skill_name/SKILL.md" &&
            ! -L "$SOURCE_GENERAL_SKILLS_DIR/$skill_name" ]]; then
            echo "Duplicate skill name across skills/general/ and skills/${selected_target}/: $skill_name" >&2
            return 1
        fi
        # Codex 只提供 codex-create-worktree。其他目标保留通用创建入口。
        if [[ "$selected_target" == codex && "$skill_name" == create-worktree ]]; then
            continue
        fi
        printf '%s\t%s\n' "$skill_name" "$skill_dir"
    done <<< "$skill_directories" | sort -t $'\t' -k1,1 | cut -f2-
}

choose_skill() {
    local -a skill_names=()
    local skill_dir=""
    local selected_name=""

    for skill_dir in "$@"; do
        skill_names+=("${skill_dir##*/}")
    done

    echo "Available skills:" >&2
    select selected_name in "all" "${skill_names[@]}" "exit"; do
        case "$selected_name" in
            "")
                echo "Invalid selection, try again." >&2
                ;;
            "all")
                printf '%s\n' "$ALL_SKILLS_SENTINEL"
                return 0
                ;;
            "exit")
                printf '%s\n' "$EXIT_SENTINEL"
                return 0
                ;;
            *)
                for skill_dir in "$@"; do
                    if [[ "${skill_dir##*/}" == "$selected_name" ]]; then
                        printf '%s\n' "$skill_dir"
                        return 0
                    fi
                done
                ;;
        esac
    done

    abort_closed_input
}

render_agents_file() {
    printf '```text\n'
    printf 'Installation metadata generated by sync-agents.sh.\n'
    printf 'Instruction file: %s/AGENTS.md\n' "$1"
    printf 'Reference root: %s/%s/\n' "$1" "$2"
    printf '```\n\n'
    cat "$SOURCE_AGENTS_FILE"
}

sync_agents_file() (
    local target_root="$1"
    local references_subpath="${2:-references}"
    local generated_dir=""

    mkdir -p -- "$target_root"
    target_root="$(
        cd -P -- "$target_root" || exit 1
        if [[ "$PWD" == *$'\n'* || "$PWD" == *$'\r'* ]]; then
            echo "Rules target path cannot contain line breaks." >&2
            exit 1
        fi
        printf '%s\n' "$PWD"
    )"
    generated_dir="$(mktemp -d "${TMPDIR:-/tmp}/sync-agents.XXXXXX")"
    trap 'rm -rf -- "$generated_dir"' EXIT

    render_agents_file "$target_root" "$references_subpath" > "$generated_dir/AGENTS.md"

    sync_path "$generated_dir/AGENTS.md" "$target_root/AGENTS.md"
    sync_path "$SOURCE_REFERENCES_DIR" "$target_root/$references_subpath"
)

validated_root() {
    local target_root=""
    local target_variable="$2"

    target_root="$(trim_spaces "$1")"
    if [[ -z "$target_root" ]]; then
        echo "$target_variable cannot be empty." >&2
        exit 1
    fi

    printf '%s\n' "$target_root"
}

sync_global_rules_dir() {
    local target_root
    local references_subpath="${3:-references}"
    target_root="$(validated_root "$1" "$2")"
    sync_agents_file "$target_root" "$references_subpath"
}

sync_codex_config_file() {
    local target_root="$1"

    uv run --frozen --project "$SCRIPT_DIR" \
        python "$CODEX_CONFIG_MERGE_SCRIPT" \
        "$SOURCE_CODEX_CONFIG_FILE" \
        "$target_root/config.toml"
}

sync_antigravity_config_file() {
    local target_root="$1"

    uv run --frozen --project "$SCRIPT_DIR" \
        python "$ANTIGRAVITY_CONFIG_MERGE_SCRIPT" \
        "$SOURCE_ANTIGRAVITY_CONFIG_FILE" \
        "$target_root/config.json"
}

sync_antigravity_mcp_config_file() {
    local target_root="$1"

    uv run --frozen --project "$SCRIPT_DIR" \
        python "$ANTIGRAVITY_CONFIG_MERGE_SCRIPT" \
        --overwrite \
        "$SOURCE_ANTIGRAVITY_MCP_CONFIG_FILE" \
        "$target_root/mcp_config.json"
}

sync_rules_target() {
    local rules_target="$1"

    case "$rules_target" in
        codex)
            sync_global_rules_dir "$CODEX_ROOT" "CODEX_ROOT"
            ;;
        workbuddy)
            sync_global_rules_dir "$WORKBUDDY_ROOT" "WORKBUDDY_ROOT"
            ;;
        opencode)
            sync_global_rules_dir "$OPENCODE_ROOT" "OPENCODE_ROOT"
            ;;
        zcode)
            sync_global_rules_dir "$ZCODE_ROOT" "ZCODE_ROOT"
            ;;
        qoder-cn)
            sync_global_rules_dir "$QODER_CN_ROOT" "QODER_CN_ROOT"
            ;;
        dsh)
            sync_agents_file "$HOME/.dsh"
            ;;
        antigravity)
            sync_global_rules_dir "$ANTIGRAVITY_ROOT" "ANTIGRAVITY_ROOT" "skills/_references"
            ;;
        *)
            echo "Unsupported rules target: $rules_target" >&2
            exit 1
            ;;
    esac
}

sync_all_rules_targets() {
    local target=""

    for target in "${SKILL_TARGETS[@]}"; do
        resolve_skill_target_root "$target" >/dev/null
    done

    for target in "${SKILL_TARGETS[@]}"; do
        sync_rules_target "$target"
    done
}

sync_skills_for_target() {
    local selected_target="$1"
    shift
    local target_root=""
    local skill=""

    target_root="$(resolve_skill_target_root "$selected_target")"
    sync_path "$SOURCE_SHARED_SKILLS_DIR" "$target_root/skills/_shared"
    for skill in "$@"; do
        sync_path "$skill" "$target_root/skills/${skill##*/}"
    done
}

sync_all_skills_targets() {
    local target=""
    local skill_paths=""
    local skill=""
    local -a skills=()

    for target in "${SKILL_TARGETS[@]}"; do
        resolve_skill_target_root "$target" >/dev/null
        skill_paths="$(discover_compatible_skills "$target")"
        if [[ -z "$skill_paths" ]]; then
            echo "No compatible skills found for $target under: $SOURCE_SKILLS_DIR" >&2
            return 1
        fi
    done

    for target in "${SKILL_TARGETS[@]}"; do
        skills=()
        skill_paths="$(discover_compatible_skills "$target")"
        while IFS= read -r skill; do
            skills+=("$skill")
        done <<< "$skill_paths"
        sync_skills_for_target "$target" "${skills[@]}"
    done
}

sync_skills() {
    local -a skills=()
    local -a selected_skills=()
    local skill=""
    local skill_paths=""
    local selected_skill=""
    local selected_target=""

    selected_target="$(choose_skill_target)"
    if [[ "$selected_target" == "$EXIT_SENTINEL" ]]; then
        exit 0
    fi

    if [[ "$selected_target" == "$ALL_TARGETS_SENTINEL" ]]; then
        sync_all_skills_targets
        return 0
    fi

    skill_paths="$(discover_compatible_skills "$selected_target")"
    if [[ -z "$skill_paths" ]]; then
        echo "No compatible skills found for $selected_target under: $SOURCE_SKILLS_DIR" >&2
        return 1
    fi
    while IFS= read -r skill; do
        skills+=("$skill")
    done <<< "$skill_paths"

    selected_skill="$(choose_skill "${skills[@]}")"
    if [[ "$selected_skill" == "$EXIT_SENTINEL" ]]; then
        exit 0
    fi

    if [[ "$selected_skill" == "$ALL_SKILLS_SENTINEL" ]]; then
        selected_skills=("${skills[@]}")
    else
        selected_skills=("$selected_skill")
    fi

    sync_skills_for_target "$selected_target" "${selected_skills[@]}"
}

preview_usage() {
    echo 'Usage: ./sync-agents.sh [--check|--dry-run [codex|agy|both] [all|rules|skills|config] [SKILL]]'
    echo 'No arguments: interactive sync. Preview defaults to Codex and Antigravity.'
    echo '--check: 0 clean, 1 differences. --dry-run: 0 on successful preview. Errors: 2.'
}

preview_sync() {
    local mode="$1" host="${2-both}" scope="${3-all}" skill="${4-all}"
    local target root refs skill_paths result=0 status
    local -a targets stages
    case "$host" in
        both) targets=(codex antigravity) ;;
        codex) targets=(codex) ;;
        agy|antigravity) targets=(antigravity) ;;
        *) preview_usage >&2; return 2 ;;
    esac
    case "$scope" in
        all|rules|skills|config) ;;
        *) preview_usage >&2; return 2 ;;
    esac
    if [[ $# -gt 4 || -z "$skill" || ( $# -eq 4 && "$scope" != skills ) ]]; then
        preview_usage >&2
        return 2
    fi
    if ! command_exists uv; then
        echo "Preview requires uv and local Python 3.11+." >&2
        return 2
    fi

    for target in "${targets[@]}"; do
        root="$(resolve_skill_target_root "$target")" || return 2
        if [[ -L "$root" && ! -d "$root" ]]; then
            echo "Cannot resolve target directory for $target." >&2
            return 2
        fi
        if [[ -d "$root" ]]; then
            root="$(cd -P -- "$root" && pwd -P)" || return 2
        fi
        if [[ "$root" == *$'\n'* || "$root" == *$'\r'* ]]; then
            echo "Invalid target path." >&2
            return 2
        fi
        refs=references
        if [[ "$target" == antigravity ]]; then refs=skills/_references; fi
        skill_paths=""
        if [[ "$scope" == all || "$scope" == skills ]]; then
            skill_paths="$(discover_compatible_skills "$target")" || return 2
        fi
        if {
            if [[ "$scope" == all || "$scope" == rules ]]; then
                render_agents_file "$root" "$refs"
            fi
        } | uv run --offline --no-cache --no-project --no-python-downloads --python '>=3.11' \
            python -B "$SCRIPT_DIR/scripts/preview_sync.py" "$mode" "$target" "$root" \
            "$refs" "$scope" "$skill" "$skill_paths"; then
            continue
        else
            stages=("${PIPESTATUS[@]}")
            if [[ "${stages[0]}" != 0 ]]; then return 2; fi
            status=${stages[1]}
            if [[ "$status" == 3 ]]; then
                if [[ "$result" == 0 ]]; then result=1; fi
            else
                result=2
            fi
        fi
    done
    return "$result"
}

main() {
    local content=""
    local rules_target=""
    local config_target=""

    if [[ $# -gt 0 ]]; then
        case "$1" in
            --check|--dry-run) preview_sync "$@"; return ;;
            --help|-h) preview_usage; return ;;
            *) preview_usage >&2; return 2 ;;
        esac
    fi

    require_file "$SOURCE_AGENTS_FILE" "Codex AGENTS source file"
    require_file "$SOURCE_CODEX_CONFIG_FILE" "Codex config source file"
    require_file "$SOURCE_OPENCODE_CONFIG_FILE" "OpenCode config source file"
    require_file "$SOURCE_ANTIGRAVITY_CONFIG_FILE" "Antigravity config source file"
    require_file "$SOURCE_ANTIGRAVITY_MCP_CONFIG_FILE" "Antigravity MCP config source file"
    require_dir "$SOURCE_RULES_DIR" "Rules source directory"
    require_dir "$SOURCE_REFERENCES_DIR" "Rules references source directory"
    require_dir "$SOURCE_SKILLS_DIR" "Skills source directory"
    require_dir "$SOURCE_SHARED_SKILLS_DIR" "Shared skills source directory"

    require_command diff

    content="$(choose_content)"
    if [[ "$content" == "$EXIT_SENTINEL" ]]; then
        exit 0
    fi

    if [[ "$content" == "skills" ]]; then
        sync_skills
        return 0
    fi

    if [[ "$content" == "config" ]]; then
        config_target="$(choose_config_target)"
        if [[ "$config_target" == "$EXIT_SENTINEL" ]]; then
            exit 0
        fi

        if [[ "$config_target" == "codex" ]]; then
            require_file "$CODEX_CONFIG_MERGE_SCRIPT" "Codex config merge script"
            require_command uv

            CODEX_ROOT="$(validated_root "$CODEX_ROOT" CODEX_ROOT)"

            sync_codex_config_file "$CODEX_ROOT"
            return 0
        fi

        if [[ "$config_target" == "antigravity" ]]; then
            require_file "$ANTIGRAVITY_CONFIG_MERGE_SCRIPT" "Antigravity config merge script"
            require_command uv

            ANTIGRAVITY_ROOT="$(validated_root "$ANTIGRAVITY_ROOT" ANTIGRAVITY_ROOT)"

            sync_antigravity_config_file "$ANTIGRAVITY_ROOT"
            sync_antigravity_mcp_config_file "$ANTIGRAVITY_ROOT"
            return 0
        fi

        require_file "$OPENCODE_CONFIG_MERGE_SCRIPT" "OpenCode config merge script"
        require_command uv
        OPENCODE_ROOT="$(validated_root "$OPENCODE_ROOT" OPENCODE_ROOT)"
        uv run --frozen --project "$SCRIPT_DIR" \
            python "$OPENCODE_CONFIG_MERGE_SCRIPT" \
            "$SOURCE_OPENCODE_CONFIG_FILE" \
            "$OPENCODE_ROOT/opencode.jsonc"
        return 0
    fi

    rules_target="$(choose_rules_target)"
    if [[ "$rules_target" == "$EXIT_SENTINEL" ]]; then
        exit 0
    fi

    if [[ "$rules_target" == "$ALL_TARGETS_SENTINEL" ]]; then
        sync_all_rules_targets
        return 0
    fi

    sync_rules_target "$rules_target"
}

main "$@"
