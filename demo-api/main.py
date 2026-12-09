from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from scenarios import Scenario, sample

app = FastAPI(title="Drift demo")
app.state.scenario = "original"
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class Selection(BaseModel):
    name: Scenario


@app.get("/scenario")
def scenario():
    return {"name": app.state.scenario}


@app.post("/scenario")
def change(selection: Selection):
    app.state.scenario = selection.name
    return scenario()


@app.get("/users/{id}")
def user(id: int):
    return sample("users", id, app.state.scenario)


@app.get("/products/{id}")
def product(id: int):
    return sample("products", id, app.state.scenario)


@app.get("/orders/{id}")
def order(id: int):
    return sample("orders", id, app.state.scenario)
