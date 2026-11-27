from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="Restaurant RAG Recommender API",
    description="Starter FastAPI backend for location-aware restaurant recommendations.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RecommendationRequest(BaseModel):
    query: str = Field(..., min_length=1, examples=["spicy momos"])
    location: str = Field(..., min_length=1, examples=["Sector V, Kolkata"])
    lat: float | None = Field(default=None, examples=[22.5726])
    lng: float | None = Field(default=None, examples=[88.4344])


class RestaurantItem(BaseModel):
    name: str
    rating: float | None = None
    platform: str = "Web"
    highlight: str
    redirect_url: str


class RecommendationResponse(BaseModel):
    summary: str
    restaurants: list[RestaurantItem]


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Restaurant RAG Recommender API is running"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/recommend", response_model=RecommendationResponse)
async def recommend_restaurants(payload: RecommendationRequest) -> RecommendationResponse:
    return RecommendationResponse(
        summary=(
            f"Starter placeholder for '{payload.query}' near {payload.location}. "
            "Connect your RAG pipeline in app/services/."
        ),
        restaurants=[
            RestaurantItem(
                name="Sample Spot",
                rating=4.3,
                platform="Zomato",
                highlight="Placeholder item until web search and RAG retrieval are connected.",
                redirect_url="https://www.zomato.com/",
            )
        ],
    )
