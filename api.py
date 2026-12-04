# api.py — FastAPI wrapper for shapi__1_.py
# endpoints: POST /check  |  POST /product  |  GET /
# drop this file next to shapi__1_.py and run:
#   uvicorn api:app --host 0.0.0.0 --port 8000

import importlib.util, os, sys
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ── load the checker module ───────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_PATH = os.path.join(_HERE, "shapi__1_.py")

_spec = importlib.util.spec_from_file_location("shapi", _PATH)
_mod  = importlib.util.module_from_spec(_spec)
sys.modules["shapi"] = _mod
_spec.loader.exec_module(_mod)

app = FastAPI(title="Shopify Checker API")

# ── models ────────────────────────────────────────────────────────
class CheckReq(BaseModel):
    card:   str          # NUMBER|MM|YY|CVV
    site:   str          # shopify store url
    amount: float = 1.0  # target amount

class ProductReq(BaseModel):
    site:   str
    amount: float = 1.0

# ── routes ────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"alive": True, "endpoints": ["/check", "/product"]}


@app.post("/product")
async def find_product(req: ProductReq):
    """find nearest product to target amount on a shopify store"""
    result = await _mod.fp(req.site, req.amount)
    if result.get("status") != "FOUND":
        raise HTTPException(400, detail=result)
    return result


@app.post("/check")
async def check_card(req: CheckReq):
    """
    check a card against a shopify store.
    returns verdict: ORDER_PLACED / DECLINED / 3DS / ERROR / etc.
    """
    if len(req.card.split("|")) != 4:
        raise HTTPException(400, detail="card format: NUMBER|MM|YY|CVV")

    result = await _mod.ck(req.site, req.amount, req.card.strip())
    return {
        "status": result.get("status"),
        "detail": result.get("detail", ""),
        "card":   req.card[:6] + "xxxxxx" + req.card.split("|")[0][-4:],
        "site":   req.site,
        "amount": req.amount,
    }
