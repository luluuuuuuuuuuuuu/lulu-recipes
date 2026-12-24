from pydantic import BaseModel, Field
from typing import Literal

class Ingredient(BaseModel):
    name: str = Field(description="食材名称")
    quantity: float = Field(description="食材用量")
    unit: str = Field(description="用量单位")


class CookingStep(BaseModel):
    step_number: int = Field(description="步骤序号")
    instruction: str = Field(description="操作说明")
    heat: str | None = Field(default=None, description="火候")
    duration: float | None = Field(default=None, description="耗时，单位为分钟")


class Recipe(BaseModel):
    recipe_name: str = Field(description="菜品名称")
    description: str = Field(description="菜品简介")
    cooking_time: int = Field(description="烹饪总时间，单位为分钟")
    difficulty: Literal["简单", "中等", "困难"]
    servings: int = Field(description="用餐人数")
    cooking_method: str = Field(description="烹饪方式")
    ingredients: list[Ingredient] = Field(description="食材清单")
    steps: list[CookingStep] = Field(description="烹饪步骤")
    tips: list[str] = Field(description="烹饪小贴士")
    sources: list[str] = Field(default_factory=list, description="参考来源链接")


class RecipeResult(BaseModel):
    recipes: list[Recipe] = Field(max_length=3, description="推荐的食谱")
    reason: str | None = Field(default=None, description="不足三道菜时的原因")