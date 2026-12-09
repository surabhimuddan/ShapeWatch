from pydantic import BaseModel, Field, JsonValue


class InferRequest(BaseModel):
    samples: list[JsonValue] = Field(min_length=1)


class CompareRequest(BaseModel):
    before: JsonValue
    after: JsonValue


from typing import Literal
from pydantic import HttpUrl, field_validator


class ProjectInput(BaseModel):
    name: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    upstream_base_url: HttpUrl

    @field_validator("upstream_base_url")
    @classmethod
    def plain_base(cls, url):
        if (
            url.username
            or url.password
            or url.query is not None
            or url.fragment is not None
        ):
            raise ValueError(
                "Use an HTTP base URL without credentials, query or fragment."
            )
        return url


class RouteInput(BaseModel):
    method: str = Field(pattern=r"^[A-Za-z]+$")
    template: str = Field(pattern=r"^/[^?#]*$")


class ObservationInput(BaseModel):
    project_id: int
    method: str = Field(pattern=r"^[A-Za-z]+$")
    path: str = Field(pattern=r"^/")
    status_code: int = Field(ge=100, le=599)
    media_type: str = "application/json"
    body: JsonValue


class ReviewInput(BaseModel):
    review_status: Literal["open", "acknowledged", "resolved"]
