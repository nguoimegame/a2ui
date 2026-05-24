import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part

# Import our agent config and LLM
from agent import a2ui_agent

app = FastAPI(title="A2UI Agent Backend")

# Enable CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Session Service globally
session_service = InMemorySessionService()

class ChatRequest(BaseModel):
    message: str
    sessionId: Optional[str] = None

class ActionRequest(BaseModel):
    name: str
    surfaceId: str
    sourceComponentId: str
    payload: Optional[Dict[str, Any]] = None
    dataModel: Dict[str, Any]

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    session_id = req.sessionId or str(uuid.uuid4())
    
    # Check/Create ADK Session
    session = await session_service.get_session(app_name="a2ui_chat", user_id="default_user", session_id=session_id)
    if not session:
        await session_service.create_session(
            app_name="a2ui_chat",
            user_id="default_user",
            session_id=session_id
        )

    # Initialize ADK Runner
    runner = Runner(
        app_name="a2ui_chat",
        agent=a2ui_agent,
        session_service=session_service,
        auto_create_session=True
    )

    # Run agent
    user_message = Content(role="user", parts=[Part.from_text(text=req.message)])
    events = runner.run(
        user_id="default_user",
        session_id=session_id,
        new_message=user_message
    )

    # Accumulate model response text
    full_text = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if hasattr(part, "text") and part.text:
                    full_text += part.text

    # Parse A2UI objects from lines
    chat_text_lines = []
    a2ui_messages = []
    
    for line in full_text.splitlines():
        trimmed = line.strip()
        if trimmed.startswith('{"version":') and trimmed.endswith('}'):
            try:
                import json
                a2ui_messages.append(json.loads(trimmed))
            except Exception:
                chat_text_lines.append(line)
        elif trimmed:
            chat_text_lines.append(line)

    return {
        "sessionId": session_id,
        "text": "\n".join(chat_text_lines),
        "a2ui": a2ui_messages
    }

@app.post("/api/action")
async def action_endpoint(req: ActionRequest):
    name = req.name
    surface_id = req.surfaceId
    data_model = req.dataModel
    payload = req.payload or {}

    response_a2ui = []

    # 1. TODO FLOW ACTIONS
    if surface_id == "todo":
        tasks = data_model.get("tasks", [])
        new_task = data_model.get("newTask", "")

        if name == "add_task":
            if new_task.strip():
                tasks.append({"text": new_task.strip(), "completed": False})
                new_task = ""
        elif name == "delete_task":
            idx = payload.get("index")
            if idx is not None and 0 <= idx < len(tasks):
                tasks.pop(idx)

        # Regnerate components flat list
        components = [
            {"id": "root", "component": "Column", "children": ["title", "add-row", "list-container"]},
            {"id": "title", "component": "Text", "text": "### Task Manager"},
            {"id": "add-row", "component": "Row", "children": ["new-task-input", "add-btn"]},
            {"id": "new-task-input", "component": "TextField", "label": "", "placeholder": "Enter task name...", "value": {"path": "/newTask"}},
            {"id": "add-btn", "component": "Button", "label": "Add Task", "action": {"type": "click", "payload": {"name": "add_task"}}},
            {"id": "list-container", "component": "Column", "children": [f"task-{i}" for i in range(len(tasks))]}
        ]

        for i, t in enumerate(tasks):
            components.extend([
                {"id": f"task-{i}", "component": "Row", "children": [f"task-{i}-check", f"task-{i}-text", f"task-{i}-delete"]},
                {"id": f"task-{i}-check", "component": "CheckBox", "label": "", "value": {"path": f"/tasks/{i}/completed"}},
                {"id": f"task-{i}-text", "component": "Text", "text": t["text"]},
                {"id": f"task-{i}-delete", "component": "Button", "label": "Delete", "action": {"type": "click", "payload": {"name": "delete_task", "payload": {"index": i}}}}
            ])

        response_a2ui = [
            {
                "version": "v0.9",
                "updateComponents": {
                    "surfaceId": "todo",
                    "components": components
                }
            },
            {
                "version": "v0.9",
                "updateDataModel": {
                    "surfaceId": "todo",
                    "path": "/",
                    "value": {
                        "newTask": new_task,
                        "tasks": tasks
                    }
                }
            }
        ]

    # 2. BOOKING FLOW ACTIONS
    elif surface_id == "booking":
        if name == "confirm_reservation":
            res = data_model.get("reservation", {})
            name_val = res.get("name", "N/A")
            email_val = res.get("email", "N/A")
            party_size = res.get("partySize", "2")
            time_val = res.get("time", "N/A")

            receipt_text = (
                f"**Guest Name:** {name_val}\n\n"
                f"**Email Address:** {email_val}\n\n"
                f"**Party Size:** {party_size} Guest(s)\n\n"
                f"**Reservation Time:** {time_val}\n\n"
                "Thank you! We have reserved your table and sent a confirmation email."
            )

            components = [
                {"id": "root", "component": "Column", "children": ["success-title", "receipt-card", "restart-btn"]},
                {"id": "success-title", "component": "Text", "text": "### 🎉 Booking Confirmed!"},
                {"id": "receipt-card", "component": "Card", "children": ["receipt-text"]},
                {"id": "receipt-text", "component": "Text", "text": receipt_text},
                {"id": "restart-btn", "component": "Button", "label": "Book Another Table", "action": {"type": "click", "payload": {"name": "restart_booking"}}}
            ]

            response_a2ui = [
                {
                    "version": "v0.9",
                    "updateComponents": {
                        "surfaceId": "booking",
                        "components": components
                    }
                }
            ]
        elif name == "restart_booking":
            components = [
                {"id": "root", "component": "Column", "children": ["title", "name-input", "email-input", "party-row", "time-input", "confirm-btn"]},
                {"id": "title", "component": "Text", "text": "### Table Reservation\n*Bella Italia Restaurant*"},
                {"id": "name-input", "component": "TextField", "label": "Full Name", "placeholder": "John Doe", "value": {"path": "/reservation/name"}, "checks": [{"type": "required"}]},
                {"id": "email-input", "component": "TextField", "label": "Email Address", "placeholder": "john@example.com", "value": {"path": "/reservation/email"}, "checks": [{"type": "required"}, {"type": "email"}]},
                {"id": "party-row", "component": "Row", "children": ["party-picker"]},
                {"id": "party-picker", "component": "ChoicePicker", "label": "Party Size", "value": {"path": "/reservation/partySize"}, "options": [{"value": "1", "label": "1 Guest"}, {"value": "2", "label": "2 Guests"}, {"value": "3", "label": "3 Guests"}, {"value": "4", "label": "4 Guests"}, {"value": "5", "label": "5+ Guests"}]},
                {"id": "time-input", "component": "TextField", "label": "Reservation Date & Time", "placeholder": "e.g., 7:00 PM, Tomorrow", "value": {"path": "/reservation/time"}, "checks": [{"type": "required"}]},
                {"id": "confirm-btn", "component": "Button", "label": "Confirm Booking", "action": {"type": "click", "payload": {"name": "confirm_reservation"}}}
            ]

            response_a2ui = [
                {
                    "version": "v0.9",
                    "updateComponents": {
                        "surfaceId": "booking",
                        "components": components
                    }
                },
                {
                    "version": "v0.9",
                    "updateDataModel": {
                        "surfaceId": "booking",
                        "path": "/",
                        "value": {"reservation": {"name": "", "email": "", "partySize": "2", "time": ""}}
                    }
                }
            ]

    # 3. PIZZA FLOW ACTIONS
    elif surface_id == "pizza":
        if name == "place_pizza_order":
            pizza = data_model.get("pizza", {})
            size = pizza.get("size", "medium")
            crust = pizza.get("crust", "thin")
            toppings = pizza.get("toppings", {})

            # Pricing calculation
            prices = {"small": 8, "medium": 12, "large": 15}
            base_price = prices.get(size, 12)
            crust_price = 2 if crust == "stuffed" else 0
            
            active_toppings = [k for k, v in toppings.items() if v]
            toppings_price = len(active_toppings) * 1
            
            total_price = base_price + crust_price + toppings_price
            toppings_str = ", ".join([t.capitalize() for t in active_toppings]) if active_toppings else "None"

            receipt_text = (
                f"**Size:** {size.capitalize()} (${base_price})\n\n"
                f"**Crust:** {crust.capitalize()} Crust (+${crust_price})\n\n"
                f"**Toppings:** {toppings_str} (+${toppings_price})\n\n"
                f"### **Total Amount:** ${total_price}\n\n"
                "Your delicious custom pizza has been ordered! It will be ready in 20 minutes."
            )

            components = [
                {"id": "root", "component": "Column", "children": ["pizza-success", "pizza-receipt-card", "restart-pizza-btn"]},
                {"id": "pizza-success", "component": "Text", "text": "### 🍕 Order Confirmed!"},
                {"id": "pizza-receipt-card", "component": "Card", "children": ["pizza-receipt-text"]},
                {"id": "pizza-receipt-text", "component": "Text", "text": receipt_text},
                {"id": "restart-pizza-btn", "component": "Button", "label": "Build Another Pizza", "action": {"type": "click", "payload": {"name": "restart_pizza"}}}
            ]

            response_a2ui = [
                {
                    "version": "v0.9",
                    "updateComponents": {
                        "surfaceId": "pizza",
                        "components": components
                    }
                }
            ]
        elif name == "restart_pizza":
            components = [
                {"id": "root", "component": "Column", "children": ["title", "size-picker", "crust-picker", "toppings-title", "topping-pep", "topping-mus", "topping-oli", "order-btn"]},
                {"id": "title", "component": "Text", "text": "### Custom Pizza Builder"},
                {"id": "size-picker", "component": "ChoicePicker", "label": "Size", "value": {"path": "/pizza/size"}, "options": [{"value": "small", "label": "Small ($8)"}, {"value": "medium", "label": "Medium ($12)"}, {"value": "large", "label": "Large ($15)"}]},
                {"id": "crust-picker", "component": "ChoicePicker", "label": "Crust Type", "value": {"path": "/pizza/crust"}, "options": [{"value": "thin", "label": "Thin Crust"}, {"value": "thick", "label": "Thick Crust"}, {"value": "stuffed", "label": "Stuffed Crust (+$2)"}]},
                {"id": "toppings-title", "component": "Text", "text": "**Toppings (+$1 each)**"},
                {"id": "topping-pep", "component": "CheckBox", "label": "Pepperoni", "value": {"path": "/pizza/toppings/pepperoni"}},
                {"id": "topping-mus", "component": "CheckBox", "label": "Mushrooms", "value": {"path": "/pizza/toppings/mushrooms"}},
                {"id": "topping-oli", "component": "CheckBox", "label": "Olives", "value": {"path": "/pizza/toppings/olives"}},
                {"id": "order-btn", "component": "Button", "label": "Place Order", "action": {"type": "click", "payload": {"name": "place_pizza_order"}}}
            ]

            response_a2ui = [
                {
                    "version": "v0.9",
                    "updateComponents": {
                        "surfaceId": "pizza",
                        "components": components
                    }
                },
                {
                    "version": "v0.9",
                    "updateDataModel": {
                        "surfaceId": "pizza",
                        "path": "/",
                        "value": {"pizza": {"size": "medium", "crust": "thin", "toppings": {"pepperoni": True, "mushrooms": False, "olives": False}}}
                    }
                }
            ]

    # 4. BASIC CATALOG SHOWCASE ACTIONS
    elif surface_id == "catalog":
        showcase = data_model.get("showcase", {})
        text_val = showcase.get("text", "")
        checked_val = showcase.get("checked", False)
        choice_val = showcase.get("choice", "opt2")
        slider_val = showcase.get("slider", 45)
        datetime_val = showcase.get("datetime", "2026-05-25T12:00")
        modal_open = showcase.get("modalOpen", False)

        if name == "showcase_action":
            text_val = "Button Clicked! 🎉"
            checked_val = not checked_val
        elif name == "open_modal":
            modal_open = True
        elif name == "close_modal":
            modal_open = False
        elif name == "reset_showcase":
            text_val = "A2UI v0.9 rocks!"
            checked_val = True
            choice_val = "opt2"
            slider_val = 45
            datetime_val = "2026-05-25T12:00"
            modal_open = False

        response_a2ui = [
            {
                "version": "v0.9",
                "updateDataModel": {
                    "surfaceId": "catalog",
                    "path": "/",
                    "value": {
                        "showcase": {
                            "text": text_val,
                            "checked": checked_val,
                            "choice": choice_val,
                            "slider": slider_val,
                            "datetime": datetime_val,
                            "modalOpen": modal_open
                        }
                    }
                }
            }
        ]

    return {
        "a2ui": response_a2ui
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=5000, reload=True)
