
from core import *
import bucket
import r2_Catalog

from fastapi import FastAPI
import logging
logger = logging.getLogger(__name__)

app = FastAPI()

app.include_router(bucket.router)
app.include_router(r2_Catalog.router)

@app.get("/")
def root():
    tables_name = ["Transaction", ]

    return {"message": "API is running",
            "version": "1.0",
            "Tables": tables_name
            }




