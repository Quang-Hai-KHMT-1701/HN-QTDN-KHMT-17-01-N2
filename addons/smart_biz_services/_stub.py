class NoOpResult(dict):
    """Kết quả rỗng: falsy, lặp rỗng, mọi thuộc tính/lời gọi trả về chính nó."""

    def __getattr__(self, item):
        return self

    def __call__(self, *args, **kwargs):
        return self


class NoOpService:
    """Dịch vụ giả: mọi phương thức trả về :class:`NoOpResult` (không làm gì)."""

    def __init__(self, *args, **kwargs):
        pass

    def __getattr__(self, item):
        return NoOpResult()
