from fastapi import FastAPI, status, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from collections.abc import Callable
from typing import Literal
from datetime import date

carriers:list[dict[str, str|int]] = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments:list[dict[str, str|int]] = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class Carrier(BaseModel):
    
    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt= 0)
    status: Literal["ACTIVE", "SUSPENDED", "INACTIVE"] = Field(..., examples=["ACTIVE", "SUSPENDED", "INACTIVE"])

class Shipment(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )
    carrier_id: int
    order_reference: str
    total_weight: int = Field(...,gt = 0)
    dispatch_date: date 
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]

app = FastAPI()

find_the:Callable[[list[dict[str, str |int]], int], dict[str, str | int] | None] = lambda the_list, code: next((carri for carri in the_list if carri["id"] == code), None)
get_the_lastest_id: Callable[[list[dict[str, str | int]]], int] = lambda the_list: int(max(carrier["id"] for carrier in the_list)) + 1
check_if_duplicate:Callable[[list[dict[str, str | int]], str], bool] = lambda the_list, code: any(carrier["code"] == code for carrier in the_list)

@app.get("/carriers", tags=["Carriers"], status_code=status.HTTP_200_OK)
async def get_all_carrier() -> dict[str, str | list[dict[str, str | int]]]:
    return {
        "message": "Danh sách các đối tác",
        "data": carriers
    }
    
@app.get("/carriers/{carrier_id}", tags=["Get_Carriers"], status_code=status.HTTP_200_OK)
async def get_detail_carrier(carrier_id:int) -> dict[str, str|dict[str, str |int]]:
    the_detail = find_the(carriers, carrier_id)
    if the_detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lỗi ! Mã đối tác không tìm thấy"
        )
    return {
        "message": "Chi tiết mã vận",
        "data": the_detail
    }
    
@app.post("/carriers", tags=["Add_Carriers"], status_code=status.HTTP_201_CREATED)
async def add_carrier(add_carrier: Carrier):
    if check_if_duplicate(carriers, add_carrier.code):
        raise HTTPException (
            status_code=status.HTTP_409_CONFLICT,
            detail="Lỗi Mã này đã tồn tại !!"
        )
        
    carriers.append({
        "id": get_the_lastest_id(carriers),
        **add_carrier.model_dump()
    })
    return {
        "message": "Thêm thành công đối tác vận chuyển"
    }
@app.put("/carriers/{carrier_id}",tags=["Update_Carriers"], status_code=status.HTTP_202_ACCEPTED )
async def update_carrier(carrier_id: int, update_carrier:Carrier):
    the_update_carrier = find_the(carriers, carrier_id)
    if the_update_carrier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mã đối tác không tồn tại !"
        )
    if check_if_duplicate(carriers, update_carrier.code):
        raise HTTPException (
            status_code=status.HTTP_409_CONFLICT,
            detail="Lỗi Mã này đã tồn tại !!"
        )
    the_update_carrier.update(
        {
            **update_carrier.model_dump()
        }
    )
    return {
        "message": "Đã cập nhật thành công "
    }
    
@app.delete("/carriers/{carrier_id}",tags=["Delete_Carriers"], status_code=status.HTTP_202_ACCEPTED)
async def delete_carrier(carrier_id:int):
    the_delete_carrier = find_the(carriers, carrier_id)
    if the_delete_carrier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found "
        )
    carriers.remove(the_delete_carrier)
    return {
        "message": "Xóa mã đơn vận thành công !"
    }

check_is_duplicate_the_shipment:Callable[[list[dict[str, str | int ]], Shipment], bool] = lambda the_list, add_shipment: any(ship["dispatch_date"] == str(add_shipment.dispatch_date) and ship["shift"] == str(add_shipment.shift) for  ship in the_list)


@app.post("/shipments",tags=["Add_Shipment"], status_code=status.HTTP_201_CREATED )
async def add_shipment(add_shipment:Shipment):
    the_carrier = find_the(carriers, add_shipment.carrier_id)
    if the_carrier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lỗi , Mã vận đơn không tồn tại trong danh sách"
        )
    if the_carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lỗi ! Chỉ được lấy Mã vận đơn là ACTIVE"
        )
    if add_shipment.total_weight > int(the_carrier["max_weight_capacity"]):
        raise HTTPException (
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lỗi số lượng vượt mức cho phép"
        )
    if check_is_duplicate_the_shipment(shipments, add_shipment):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lỗi ! Shipment không được trùng ngày và trùng shift"
        )
    shipments.append(
        {
            "id": get_the_lastest_id(shipments),
            **add_shipment.model_dump(mode="json")
        }
    )
    return {
        "Thêm Thành công !"
    }
    
@app.get("/carrier/filter", tags=["Filter_Shipments"], status_code=status.HTTP_200_OK )
async def filter_shipment(keyword:str = Query(None), status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"] =  Query(None), min_weight:int = Query(None)) -> dict[str, str | int |list[dict[str, str |int]]]:
    result = [
        ship for ship in carriers
        if (not keyword or keyword.lower() in str(ship["code"]).lower() or keyword.lower() in str(ship["name"]).lower())
        and (not status or status == str(ship["status"]))
        and (not min_weight or min_weight <= int(ship["max_weight_capacity"]))
    ]
    
    return {
        "message": "Danh sách đã được lọc",
        "data": result
    }
@app.get("/shipments", tags=["Get_Shipments"], status_code=status.HTTP_200_OK )
async def get_all_shipments() -> dict[str, str | list[dict[str, str |int ]]]:
    return {
        "message": "Danh sách các đơn vận ",
        "data": shipments
    }
    
