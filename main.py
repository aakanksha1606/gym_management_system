from fastapi import FastAPI,HTTPException,Query
from typing import List,Optional
from pydantic import BaseModel, Field
from math import ceil

class EnrollRequest(BaseModel):
    member_name: str = Field(..., min_length=2)
    plan_id: int = Field(..., gt=0)
    phone: str = Field(..., min_length=10)
    start_month: str = Field(..., min_length=3)
    payment_mode: str = "cash"
    referral_code: str = "" 

class NewPlan(BaseModel):
    name: str = Field(..., min_length=2)
    duration_months: int = Field(..., gt=0)
    price: int = Field(..., gt=0)
    includes_classes: bool = False
    includes_trainer: bool = False

class ClassBookingRequest(BaseModel):
    member_name: str = Field(..., min_length=2)
    class_name: str = Field(..., min_length=2)
    class_date: str = Field(..., min_length=3)

app = FastAPI()
def home():
    return {"message": "Welcome to IronFit Gym"}

# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to IronFit Gym"}

# Plans data
plans = [
    {
        "id": 1,
        "name": "Basic",
        "duration_months": 1,
        "price": 1000,
        "includes_classes": False,
        "includes_trainer": False
    },
    {
        "id": 2,
        "name": "Standard",
        "duration_months": 3,
        "price": 2500,
        "includes_classes": True,
        "includes_trainer": False
    },
    {
        "id": 3,
        "name": "Premium",
        "duration_months": 6,
        "price": 4500,
        "includes_classes": True,
        "includes_trainer": True
    },
    {
        "id": 4,
        "name": "Elite",
        "duration_months": 12,
        "price": 8000,
        "includes_classes": True,
        "includes_trainer": True
    },
    {
        "id": 5,
        "name": "Basic Plus",
        "duration_months": 2,
        "price": 1800,
        "includes_classes": False,
        "includes_trainer": True
    }
]

def find_plan(plan_id: int):
    for plan in plans:
        if plan["id"] == plan_id:
            return plan
    return None

def calculate_membership_fee(base_price: int, duration_months: int, payment_mode: str, referral_code: str):
    breakdown = {
        "base_price": base_price,
        "duration_discount": 0,
        "referral_discount": 0,
        "processing_fee": 0
    }

    total_price = base_price

    if duration_months >= 12:
        discount = total_price * 0.20
        breakdown["duration_discount"] = int(discount)
        total_price -= discount
    elif duration_months >= 6:
        discount = total_price * 0.10
        breakdown["duration_discount"] = int(discount)
        total_price -= discount

    if referral_code:
        referral_discount = total_price * 0.05
        breakdown["referral_discount"] = int(referral_discount)
        total_price -= referral_discount

    if payment_mode.lower() == "emi":
        breakdown["processing_fee"] = 200
        total_price += 200

    return int(total_price), breakdown

def filter_plans_logic(max_price=None, max_duration=None, includes_classes=None, includes_trainer=None):
    filtered = []

    for plan in plans:
        if max_price is not None and plan["price"] > max_price:
            continue
        if max_duration is not None and plan["duration_months"] > max_duration:
            continue
        if includes_classes is not None and plan["includes_classes"] != includes_classes:
            continue
        if includes_trainer is not None and plan["includes_trainer"] != includes_trainer:
            continue

        filtered.append(plan)

    return filtered

# GET /plans endpoint
@app.get("/plans")
def get_plans():
    prices = [plan["price"] for plan in plans]
    
    return {
        "plans": plans,
        "total": len(plans),
        "price_range": {
            "min_price": min(prices),
            "max_price": max(prices)
        }
    }

# GET /plans/summary
@app.get("/plans/summary")
def get_plans_summary():
    if not plans:
        return {
            "total_plans": 0,
            "plans_with_classes": 0,
            "plans_with_trainer": 0,
            "cheapest_plan": None,
            "most_expensive_plan": None
        }

    total_plans = len(plans)
    plans_with_classes = sum(1 for p in plans if p["includes_classes"])
    plans_with_trainer = sum(1 for p in plans if p["includes_trainer"])

    cheapest = min(plans, key=lambda x: x["price"])
    expensive = max(plans, key=lambda x: x["price"])

    return {
        "total_plans": total_plans,
        "plans_with_classes": plans_with_classes,
        "plans_with_trainer": plans_with_trainer,
        "cheapest_plan": {
            "name": cheapest["name"],
            "price": cheapest["price"]
        },
        "most_expensive_plan": {
            "name": expensive["name"],
            "price": expensive["price"]
        }
    }

@app.get("/plans/filter")
def filter_plans(
    max_price: Optional[int] = None,
    max_duration: Optional[int] = None,
    includes_classes: Optional[bool] = None,
    includes_trainer: Optional[bool] = None
):
    result = filter_plans_logic(
        max_price,
        max_duration,
        includes_classes,
        includes_trainer
    )

    return {
        "filtered_plans": result,
        "total": len(result)
    }

@app.post("/plans", status_code=201)
def create_plan(plan: NewPlan):

    # Check duplicate name (case-insensitive)
    for existing in plans:
        if existing["name"].lower() == plan.name.lower():
            raise HTTPException(status_code=400, detail="Plan with this name already exists")

    # Generate new ID
    new_id = max(p["id"] for p in plans) + 1 if plans else 1

    new_plan = {
        "id": new_id,
        "name": plan.name,
        "duration_months": plan.duration_months,
        "price": plan.price,
        "includes_classes": plan.includes_classes,
        "includes_trainer": plan.includes_trainer
    }

    plans.append(new_plan)

    return new_plan

@app.put("/plans/{plan_id}")
def update_plan(
    plan_id: int,
    price: Optional[int] = None,
    includes_classes: Optional[bool] = None,
    includes_trainer: Optional[bool] = None
):
    # Find plan
    plan = find_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    # Apply only non-None updates
    if price is not None:
        plan["price"] = price

    if includes_classes is not None:
        plan["includes_classes"] = includes_classes

    if includes_trainer is not None:
        plan["includes_trainer"] = includes_trainer

    return plan

@app.get("/plans/search")
def search_plans(keyword: str = Query(..., min_length=1)):
    keyword_lower = keyword.lower()
    results = []

    for plan in plans:
        # Search by name (case-insensitive)
        if keyword_lower in plan["name"].lower():
            results.append(plan)
            continue

        # Special keyword: classes
        if keyword_lower == "classes" and plan["includes_classes"]:
            results.append(plan)
            continue

        # Special keyword: trainer
        if keyword_lower == "trainer" and plan["includes_trainer"]:
            results.append(plan)
            continue

    return {
        "matches": results,
        "total_found": len(results)
    }

@app.get("/plans/sort")
def sort_plans(sort_by: Optional[str] = "price"):
    
    valid_fields = ["price", "name", "duration_months"]

    # Validate sort_by
    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_by. Choose from {valid_fields}"
        )

    # Sort plans
    sorted_plans = sorted(plans, key=lambda x: x[sort_by])

    return {
        "sorted_by": sort_by,
        "plans": sorted_plans,
        "total": len(sorted_plans)
    }

@app.get("/plans/page")
def paginate_plans(page: int = 1, limit: int = 2):
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="page and limit must be greater than 0")

    total = len(plans)
    total_pages = ceil(total / limit)

    if page > total_pages and total_pages != 0:
        raise HTTPException(status_code=404, detail="Page not found")

    start = (page - 1) * limit
    end = start + limit

    paginated_plans = plans[start:end]

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "plans": paginated_plans
    }

@app.get("/plans/browse")
def browse_plans(
    keyword: Optional[str] = None,
    includes_classes: Optional[bool] = None,
    includes_trainer: Optional[bool] = None,
    sort_by: str = "price",
    order: str = "asc",
    page: int = 1,
    limit: int = 2
):
    result = plans.copy()

    if keyword:
        key = keyword.lower()
        temp = []

        for p in result:
            if key in p["name"].lower():
                temp.append(p)
                continue
            if key == "classes" and p["includes_classes"]:
                temp.append(p)
                continue
            if key == "trainer" and p["includes_trainer"]:
                temp.append(p)
                continue

        result = temp

    if includes_classes is not None:
        result = [p for p in result if p["includes_classes"] == includes_classes]

    if includes_trainer is not None:
        result = [p for p in result if p["includes_trainer"] == includes_trainer]

    valid_sort_fields = ["price", "name", "duration_months"]
    if sort_by not in valid_sort_fields:
        raise HTTPException(status_code=400, detail=f"Invalid sort_by. Choose from {valid_sort_fields}")

    reverse = True if order == "desc" else False

    result = sorted(result, key=lambda x: x[sort_by], reverse=reverse)

    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="page and limit must be greater than 0")

    total = len(result)
    total_pages = ceil(total / limit) if total > 0 else 0

    if page > total_pages and total_pages != 0:
        raise HTTPException(status_code=404, detail="Page not found")

    start = (page - 1) * limit
    end = start + limit
    paginated = result[start:end]

    return {
        "filters": {
            "keyword": keyword,
            "includes_classes": includes_classes,
            "includes_trainer": includes_trainer
        },
        "sorting": {
            "sort_by": sort_by,
            "order": order
        },
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages
        },
        "plans": paginated
    }

# GET single plan by ID
@app.get("/plans/{plan_id}")
def get_plan(plan_id: int):
    for plan in plans:
        if plan["id"] == plan_id:
            return plan

    raise HTTPException(status_code=404, detail="Plan not found")

memberships = []
membership_counter = 1

class_bookings = []
class_counter = 1

# GET /memberships endpoint
@app.get("/memberships")
def get_memberships():
    return {
        "memberships": memberships,
        "total": len(memberships)
    }

@app.get("/memberships/search")
def search_memberships(member_name: str = Query(..., min_length=1)):
    keyword = member_name.lower()

    results = [
        m for m in memberships
        if keyword in m["member_name"].lower()
    ]

    return {
        "matches": results,
        "total_found": len(results)
    }

@app.get("/memberships/sort")
def sort_memberships(sort_by: Optional[str] = "total_fee"):

    valid_fields = ["total_fee", "duration_months"]

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sort_by. Choose from {valid_fields}"
        )

    sorted_list = sorted(memberships, key=lambda x: x[sort_by])

    return {
        "sorted_by": sort_by,
        "memberships": sorted_list,
        "total": len(sorted_list)
    }

@app.get("/memberships/page")
def paginate_memberships(page: int = 1, limit: int = 2):

    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="page and limit must be greater than 0")

    total = len(memberships)
    total_pages = ceil(total / limit) if total > 0 else 0

    if page > total_pages and total_pages != 0:
        raise HTTPException(status_code=404, detail="Page not found")

    start = (page - 1) * limit
    end = start + limit

    data = memberships[start:end]

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
        "memberships": data
    }

@app.post("/memberships")
def create_membership(request: EnrollRequest):
    global membership_counter

    plan = find_plan(request.plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    total_fee, breakdown = calculate_membership_fee(
        plan["price"],
        plan["duration_months"],
        request.payment_mode,
        request.referral_code
    )

    monthly_cost = total_fee / plan["duration_months"]

    membership = {
        "membership_id": membership_counter,
        "member_name": request.member_name,
        "plan_id": plan["id"],   
        "plan_name": plan["name"],
        "duration_months": plan["duration_months"],
        "monthly_cost": round(monthly_cost, 2),
        "total_fee": total_fee,
        "status": "active",
        "discount_breakdown": breakdown
    }

    memberships.append(membership)
    membership_counter += 1

    return membership

@app.get("/classes/bookings")
def get_class_bookings():
    return {
        "class_bookings": class_bookings,
        "total": len(class_bookings)
    }

@app.post("/classes/book")
def book_class(request: ClassBookingRequest):
    global class_counter

    member_membership = None
    for m in memberships:
        if (
            m["member_name"].lower() == request.member_name.lower()
            and m["status"] == "active"
        ):
            member_membership = m
            break

    if not member_membership:
        raise HTTPException(status_code=404, detail="Active membership not found")

    plan_id = member_membership.get("plan_id")
    if not plan_id:
        raise HTTPException(status_code=400, detail="Invalid membership data (missing plan_id)")

    plan = find_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    if not plan["includes_classes"]:
        raise HTTPException(status_code=400, detail="Membership does not include classes")

    booking = {
        "booking_id": class_counter,
        "member_name": request.member_name,
        "class_name": request.class_name,
        "class_date": request.class_date
    }

    class_bookings.append(booking)
    class_counter += 1

    return {
        "message": "Class booked successfully",
        "booking": booking
    }

@app.delete("/classes/cancel/{booking_id}")
def cancel_booking(booking_id: int):
    for booking in class_bookings:
        if booking["booking_id"] == booking_id:
            class_bookings.remove(booking)
            return {"message": "Booking cancelled successfully"}

    raise HTTPException(status_code=404, detail="Booking not found")

@app.put("/memberships/{membership_id}/freeze")
def freeze_membership(membership_id: int):
    for m in memberships:
        if m["membership_id"] == membership_id:
            m["status"] = "frozen"
            return {
                "message": "Membership frozen successfully",
                "membership": m
            }

    raise HTTPException(status_code=404, detail="Membership not found")

@app.put("/memberships/{membership_id}/reactivate")
def reactivate_membership(membership_id: int):
    for m in memberships:
        if m["membership_id"] == membership_id:
            m["status"] = "active"
            return {
                "message": "Membership reactivated successfully",
                "membership": m
            }

    raise HTTPException(status_code=404, detail="Membership not found")