def distribute(boxes: int, stops: int) -> tuple[int, ...]:
    """按配送顺序分配整箱。箱数非负，站点数为正。"""
    share, extra = divmod(boxes, stops)
    return tuple(share + (index < extra) for index in range(stops))
