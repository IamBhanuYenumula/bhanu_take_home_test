from fastapi import FastAPI

app = FastAPI(title="Author_History_API")

@app.get("/")
def author():
  greet = "Hello"
  return greet