"""Closed request shapes. Monetary JSON fields are INTEGER paise, never floats."""
from enum import StrEnum
from typing import Annotated, Literal, Any
from pydantic import BaseModel, ConfigDict, Field

class SourceType(StrEnum):
    HISTORICAL_EXPLORATORY='HISTORICAL_EXPLORATORY'
    HISTORICAL_OFFICIAL_REFERENCE='HISTORICAL_OFFICIAL_REFERENCE'
    LIVE_OR_DELAYED_AUTHORIZED='LIVE_OR_DELAYED_AUTHORIZED'
    DEMO_SYNTHETIC='DEMO_SYNTHETIC'
    MANUAL_TEST_QUOTE='MANUAL_TEST_QUOTE'

class Request(BaseModel):
    model_config=ConfigDict(extra='forbid', strict=True)

class CreateAccount(Request):
    initial_paise: Annotated[int, Field(ge=100, le=100_000_000_000)]=100_000_000
    fee_bps: Annotated[int, Field(ge=0, le=1000)]=10

class SubmitOrder(Request):
    idempotency_key: Annotated[str,Field(min_length=8,max_length=80,pattern=r'^[a-zA-Z0-9_-]+$')]
    epoch: Annotated[int, Field(ge=1)]
    symbol: Annotated[str,Field(min_length=1,max_length=20,pattern=r'^[A-Z0-9-]+$')]
    side: Literal['BUY','SELL']
    quantity: Annotated[int,Field(ge=1,le=1_000_000)]
    quote_id: Annotated[str,Field(min_length=32,max_length=36,pattern=r'^[a-f0-9-]+$')]
    acknowledge_synthetic: Literal[True]

class ResetAccount(Request):
    epoch: Annotated[int,Field(ge=1)]
    confirmation: Literal['RESET_SYNTHETIC_ACCOUNT']

class Quote(BaseModel):
    id:str; symbol:str; isin:str; series:str; source_type:SourceType; source_name:str
    market_timestamp:str; receive_timestamp:str; price_paise:int; sequence:int
    quality:str; freshness_seconds:float; eligible_for_demo:bool

class Position(BaseModel):
    symbol:str; quantity:int; cost_paise:int; mark_paise:int|None
    market_value_paise:int|None; unrealized_paise:int|None; mark_status:str

class AccountView(BaseModel):
    initialized:bool
    epoch:int|None=None; initial_paise:int|None=None; cash_paise:int|None=None
    reserved_paise:int|None=None; available_paise:int|None=None; fee_bps:int|None=None
    positions:list[Position]=[]; valuation_paise:int|None=None
    realized_net_fees_paise:int|None=None; unrealized_paise:int|None=None
    total_pnl_paise:int|None=None; label:str='SYNTHETIC_DEMONSTRATION_PNL_NOT_STRATEGY_PERFORMANCE'

class OrderView(BaseModel):
    id:str; epoch:int; idempotency_key:str; symbol:str; side:Literal['BUY','SELL']
    quantity:int; quote_id:str; status:Literal['FILLED','REJECTED']; reason:str|None
    price_paise:int|None; fee_paise:int|None; gross_realized_paise:int|None
    created_at:str; filled_at:str|None; source_type:SourceType; fill_assumption:str

class ResearchPayload(BaseModel):
    version:str; label:str; data:Any; limitations:list[str]
    provenance:dict[str,str]
