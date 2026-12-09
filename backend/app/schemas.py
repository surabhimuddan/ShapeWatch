from pydantic import BaseModel, Field, JsonValue


class InferRequest(BaseModel):
    samples: list[JsonValue] = Field(min_length=1)


class CompareRequest(BaseModel):
    before: JsonValue
    after: JsonValue
