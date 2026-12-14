#!/usr/bin/env bash
# 供抓取和推送脚本加载。只检查会匹配指定远端引用的映射，拒绝写入别名或本地分支。
check_tracking_destination() {
    local source_ref=$1 mapping=$2 pattern destination prefix suffix capture resolved
    if [[ "$mapping" == ^* || "$mapping" != *:* || "$mapping" == *: ]]; then
        return 0
    fi
    pattern=${mapping%%:*}
    pattern=${pattern#+}
    destination=${mapping#*:}

    # Git 通配映射两侧各有一个星号，捕获内容可含斜杠。
    if [[ "$pattern" == *'*'* ]]; then
        prefix=${pattern%%\**}
        suffix=${pattern#*\*}
        [[ "$source_ref" == "$prefix"*"$suffix" ]] || return 0
        capture=${source_ref#"$prefix"}
        capture=${capture%"$suffix"}
        destination="${destination%%\**}$capture${destination#*\*}"
    elif [[ "$source_ref" != "$pattern" ]]; then
        return 0
    fi

    if [[ "$destination" != refs/remotes/* ]] || ! git check-ref-format "$destination"; then
        echo 'Unsafe fetch mapping: expected a valid remote-tracking ref.' >&2
        return 1
    fi
    # 悬空的符号引用也可能创建本地分支。仅退出码 1 表示普通引用或尚不存在。
    if resolved=$(git symbolic-ref --quiet "$destination"); then
        printf 'Unsafe tracking destination, symbolic ref %s -> %s.\n' "$destination" "$resolved" >&2
        return 1
    elif [[ $? != 1 ]]; then
        printf 'Cannot verify tracking ref %s.\n' "$destination" >&2
        return 1
    fi
    return 0
}
