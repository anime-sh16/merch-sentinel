from pydantic import BaseModel, Field


class MerchResponse(BaseModel):
    is_drop: bool = Field(description="Is there a drop for the J. Cole's 'The Fall Off' album clothing merch?")
    name: str = Field(description="Name of the merchandise if there is a drop.")
    reason: str = Field(description="Reason yo think it is the relevant drop.")