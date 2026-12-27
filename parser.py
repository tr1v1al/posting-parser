from pydantic import BaseModel


class Posting(BaseModel):
    pass


def parse_posting(text: str) -> Posting:
    return Posting()
