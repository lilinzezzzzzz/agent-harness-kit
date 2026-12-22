def distribute(boxes: int, stops: int) -> tuple[int, ...]:
    """按配送顺序分配整箱。箱数非负，站点数为正。"""
    share, extra = divmod(boxes, stops)
    cutoff = stops - extra
    return tuple(share + (index >= cutoff) for index in range(stops))
