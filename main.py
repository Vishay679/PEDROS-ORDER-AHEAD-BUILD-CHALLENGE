from fastapi import FastAPI

app = FastAPI()

@app.get("/") #root directory
def root():
    return {"Hello":"World!"} 