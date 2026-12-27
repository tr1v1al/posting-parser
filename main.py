from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, StringConstraints

from parser import Posting, parse_posting

app = FastAPI(title="Posting parser")


class ParseRequest(BaseModel):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50_000)
    ]


@app.post("/parse")
def parse(request: ParseRequest) -> Posting:
    return parse_posting(request.text)
