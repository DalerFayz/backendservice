from pydantic import BaseModel


class ConfigOut(BaseModel):
    config_data: str
