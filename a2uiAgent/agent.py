import asyncio
import re
from typing import AsyncGenerator
from google.adk import Agent
from google.adk.models import BaseLlm, LLMRegistry
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai.types import Content, Part

class MockA2uiLlm(BaseLlm):
    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"^a2ui-mock-model$"]

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        # 1. Parse user message text
        user_text = ""
        for content in llm_request.contents:
            if content.role == "user":
                for part in content.parts:
                    if hasattr(part, "text") and part.text:
                        user_text += part.text + " "
        
        user_text_lower = user_text.lower()
        response_text = ""
        
        # 2. Determine response based on user keywords
        if "todo" in user_text_lower or "task" in user_text_lower:
            response_text = (
                "I have created a TODO list workspace for you. You can add, toggle, and delete tasks.\n"
                '{"version": "v0.9", "createSurface": {"surfaceId": "todo", "catalogId": "https://a2ui.org/specification/v0_9/basic_catalog.json"}}\n'
                '{"version": "v0.9", "updateComponents": {"surfaceId": "todo", "components": ['
                '{"id": "root", "component": "Column", "children": ["title", "add-row", "list-container"]}, '
                '{"id": "title", "component": "Text", "text": "### Task Manager"}, '
                '{"id": "add-row", "component": "Row", "children": ["new-task-input", "add-btn"]}, '
                '{"id": "new-task-input", "component": "TextField", "label": "", "placeholder": "Enter task name...", "value": {"path": "/newTask"}}, '
                '{"id": "add-btn", "component": "Button", "label": "Add Task", "action": {"type": "click", "payload": {"name": "add_task"}}}, '
                '{"id": "list-container", "component": "Column", "children": []}'
                "]}}\n"
                '{"version": "v0.9", "updateDataModel": {"surfaceId": "todo", "path": "/", "value": {"newTask": "", "tasks": []}}}\n'
            )
        elif "book" in user_text_lower or "reserv" in user_text_lower:
            response_text = (
                "Certainly! I can help you book a table. Please fill out this reservation form:\n"
                '{"version": "v0.9", "createSurface": {"surfaceId": "booking", "catalogId": "https://a2ui.org/specification/v0_9/basic_catalog.json"}}\n'
                '{"version": "v0.9", "updateComponents": {"surfaceId": "booking", "components": ['
                '{"id": "root", "component": "Column", "children": ["title", "name-input", "email-input", "party-row", "time-input", "confirm-btn"]}, '
                '{"id": "title", "component": "Text", "text": "### Table Reservation\\n*Bella Italia Restaurant*"}, '
                '{"id": "name-input", "component": "TextField", "label": "Full Name", "placeholder": "John Doe", "value": {"path": "/reservation/name"}, "checks": [{"type": "required"}]}, '
                '{"id": "email-input", "component": "TextField", "label": "Email Address", "placeholder": "john@example.com", "value": {"path": "/reservation/email"}, "checks": [{"type": "required"}, {"type": "email"}]}, '
                '{"id": "party-row", "component": "Row", "children": ["party-picker"]}, '
                '{"id": "party-picker", "component": "ChoicePicker", "label": "Party Size", "value": {"path": "/reservation/partySize"}, "options": [{"value": "1", "label": "1 Guest"}, {"value": "2", "label": "2 Guests"}, {"value": "3", "label": "3 Guests"}, {"value": "4", "label": "4 Guests"}, {"value": "5", "label": "5+ Guests"}]}, '
                '{"id": "time-input", "component": "TextField", "label": "Reservation Date & Time", "placeholder": "e.g., 7:00 PM, Tomorrow", "value": {"path": "/reservation/time"}, "checks": [{"type": "required"}]}, '
                '{"id": "confirm-btn", "component": "Button", "label": "Confirm Booking", "action": {"type": "click", "payload": {"name": "confirm_reservation"}}}'
                "]}}\n"
                '{"version": "v0.9", "updateDataModel": {"surfaceId": "booking", "path": "/", "value": {"reservation": {"name": "", "email": "", "partySize": "2", "time": ""}}}}\n'
            )
        elif "pizza" in user_text_lower or "order" in user_text_lower:
            response_text = (
                "Welcome to Pizza Builder! Create your custom pizza below:\n"
                '{"version": "v0.9", "createSurface": {"surfaceId": "pizza", "catalogId": "https://a2ui.org/specification/v0_9/basic_catalog.json"}}\n'
                '{"version": "v0.9", "updateComponents": {"surfaceId": "pizza", "components": ['
                '{"id": "root", "component": "Column", "children": ["title", "size-picker", "crust-picker", "toppings-title", "topping-pep", "topping-mus", "topping-oli", "order-btn"]}, '
                '{"id": "title", "component": "Text", "text": "### Custom Pizza Builder"}, '
                '{"id": "size-picker", "component": "ChoicePicker", "label": "Size", "value": {"path": "/pizza/size"}, "options": [{"value": "small", "label": "Small ($8)"}, {"value": "medium", "label": "Medium ($12)"}, {"value": "large", "label": "Large ($15)"}]}, '
                '{"id": "crust-picker", "component": "ChoicePicker", "label": "Crust Type", "value": {"path": "/pizza/crust"}, "options": [{"value": "thin", "label": "Thin Crust"}, {"value": "thick", "label": "Thick Crust"}, {"value": "stuffed", "label": "Stuffed Crust (+$2)"}]}, '
                '{"id": "toppings-title", "component": "Text", "text": "**Toppings (+$1 each)**"}, '
                '{"id": "topping-pep", "component": "CheckBox", "label": "Pepperoni", "value": {"path": "/pizza/toppings/pepperoni"}}, '
                '{"id": "topping-mus", "component": "CheckBox", "label": "Mushrooms", "value": {"path": "/pizza/toppings/mushrooms"}}, '
                '{"id": "topping-oli", "component": "CheckBox", "label": "Olives", "value": {"path": "/pizza/toppings/olives"}}, '
                '{"id": "order-btn", "component": "Button", "label": "Place Order", "action": {"type": "click", "payload": {"name": "place_pizza_order"}}}'
                "]}}\n"
                '{"version": "v0.9", "updateDataModel": {"surfaceId": "pizza", "path": "/", "value": {"pizza": {"size": "medium", "crust": "thin", "toppings": {"pepperoni": True, "mushrooms": False, "olives": False}}}}}\n'
            )
        elif "catalog" in user_text_lower or "showcase" in user_text_lower or "component" in user_text_lower:
            response_text = (
                "Here is the showcase of all 18 components in the A2UI basic catalog (v0.9), organized in tabs:\n"
                '{"version": "v0.9", "createSurface": {"surfaceId": "catalog", "catalogId": "https://a2ui.org/specification/v0_9/basic_catalog.json"}}\n'
                '{"version": "v0.9", "updateComponents": {"surfaceId": "catalog", "components": ['
                '{"id": "root", "component": "Column", "children": ["title", "tabs-showcase", "demo-modal"]},'
                '{"id": "title", "component": "Text", "text": "## A2UI basic_catalog Showcase\\nThis workspace demonstrates all 18 default components defined in the A2UI standard catalog."},'
                
                # Tabs
                '{"id": "tabs-showcase", "component": "Tabs", "tabs": ['
                  '{"label": "Layout & Display", "children": ["tab-layout-col"]},'
                  '{"label": "Interactive & Inputs", "children": ["tab-inputs-col"]},'
                  '{"label": "Advanced & Modal", "children": ["tab-adv-col"]},'
                  '{"label": "Media Primitives", "children": ["tab-media-col"]}'
                ']},'

                # Tab 1: Layout & Display
                '{"id": "tab-layout-col", "component": "Column", "children": ["layout-card", "display-card"]},'
                '{"id": "layout-card", "component": "Card", "children": ["layout-title", "layout-row", "layout-divider", "layout-list"]},'
                '{"id": "layout-title", "component": "Text", "text": "### Containers & Layouts"},'
                '{"id": "layout-row", "component": "Row", "children": ["row-text-1", "row-text-2"]},'
                '{"id": "row-text-1", "component": "Text", "text": "👉 **Row Element 1**"},'
                '{"id": "row-text-2", "component": "Text", "text": "👉 **Row Element 2**"},'
                '{"id": "layout-divider", "component": "Divider"},'
                '{"id": "layout-list", "component": "List", "children": ["list-text-1", "list-text-2"]},'
                '{"id": "list-text-1", "component": "Text", "text": "• *List Item 1 (using List component)*"},'
                '{"id": "list-text-2", "component": "Text", "text": "• *List Item 2 (using List component)*"},'
                '{"id": "display-card", "component": "Card", "children": ["display-title", "display-text-md"]},'
                '{"id": "display-title", "component": "Text", "text": "### Display & Content"},'
                '{"id": "display-text-md", "component": "Text", "text": "The **Text** component parses markdown elements natively.\\n- **Bold** / *Italics*\\n- Bulleted lists\\n- Line breaks\\n- Subheaders"},'

                # Tab 2: Interactive & Inputs
                '{"id": "tab-inputs-col", "component": "Column", "children": ["inputs-card"]},'
                '{"id": "inputs-card", "component": "Card", "children": ["inputs-title", "input-text", "input-check", "input-choice", "input-slider", "input-btn-action"]},'
                '{"id": "inputs-title", "component": "Text", "text": "### Dynamic Controls"},'
                '{"id": "input-text", "component": "TextField", "label": "TextField Component", "placeholder": "Enter value...", "value": {"path": "/showcase/text"}, "checks": [{"type": "required"}]},'
                '{"id": "input-check", "component": "CheckBox", "label": "CheckBox Component (Reactive Boolean)", "value": {"path": "/showcase/checked"}},'
                '{"id": "input-choice", "component": "ChoicePicker", "label": "ChoicePicker Component", "value": {"path": "/showcase/choice"}, "options": [{"value": "opt1", "label": "Option A"}, {"value": "opt2", "label": "Option B"}, {"value": "opt3", "label": "Option C"}]},'
                '{"id": "input-slider", "component": "Slider", "label": "Slider Component (Number value)", "min": 0, "max": 100, "step": 5, "value": {"path": "/showcase/slider"}},'
                '{"id": "input-btn-action", "component": "Button", "label": "Fire Dynamic Action", "action": {"type": "click", "payload": {"name": "showcase_action"}}},'

                # Tab 3: Advanced & Modal
                '{"id": "tab-adv-col", "component": "Column", "children": ["adv-card"]},'
                '{"id": "adv-card", "component": "Card", "children": ["adv-title", "input-datetime", "btn-open-modal"]},'
                '{"id": "adv-title", "component": "Text", "text": "### Form & State triggers"},'
                '{"id": "input-datetime", "component": "DateTimeInput", "label": "DateTimeInput Component", "value": {"path": "/showcase/datetime"}},'
                '{"id": "btn-open-modal", "component": "Button", "label": "Open Overlay Modal", "action": {"type": "click", "payload": {"name": "open_modal"}}},'

                # Modal Component
                '{"id": "demo-modal", "component": "Modal", "title": "A2UI Overlay Dialog", "isOpen": {"path": "/showcase/modalOpen"}, "children": ["modal-text", "btn-close-modal"]},'
                '{"id": "modal-text", "component": "Text", "text": "This is an overlay **Modal** component. You can bind its visibility dynamically. Click below to close:"},'
                '{"id": "btn-close-modal", "component": "Button", "label": "Close Modal", "action": {"type": "click", "payload": {"name": "close_modal"}}},'

                # Tab 4: Media Primitives
                '{"id": "tab-media-col", "component": "Column", "children": ["media-card"]},'
                '{"id": "media-card", "component": "Card", "children": ["media-title", "media-icon-row", "media-image", "media-audio-title", "media-audio", "media-video-title", "media-video"]},'
                '{"id": "media-title", "component": "Text", "text": "### Media & Asset Components"},'
                '{"id": "media-icon-row", "component": "Row", "children": ["icon-1", "icon-2", "icon-3"]},'
                '{"id": "icon-1", "component": "Icon", "name": "star"},'
                '{"id": "icon-2", "component": "Icon", "name": "pizza"},'
                '{"id": "icon-3", "component": "Icon", "name": "success"},'
                '{"id": "media-image", "component": "Image", "url": "https://picsum.photos/400/200", "alt": "Showcase Image"},'
                '{"id": "media-audio-title", "component": "Text", "text": "**AudioPlayer Component:**"},'
                '{"id": "media-audio", "component": "AudioPlayer", "url": "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"},'
                '{"id": "media-video-title", "component": "Text", "text": "**Video Component:**"},'
                '{"id": "media-video", "component": "Video", "url": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4"}'
                "]}}\n"
                '{"version": "v0.9", "updateDataModel": {"surfaceId": "catalog", "path": "/", "value": {"showcase": {"text": "A2UI v0.9 rocks!", "checked": true, "choice": "opt2", "slider": 45, "datetime": "2026-05-25T12:00", "modalOpen": false}}}}\n'
            )
        else:
            response_text = (
                "Hello! I am the A2UI Agent powered by Google ADK.\n\n"
                "I support dynamic Generative UI rendering (A2UI v0.9).\n"
                "You can ask me to do any of the following:\n"
                '1. **"Book a table"** to render an interactive reservation form.\n'
                '2. **"Create a TODO list"** to try a reactive list manager.\n'
                '3. **"Order a pizza"** to design a custom pizza.\n'
                '4. **"Component Showcase"** to display all catalog components.\n\n'
                "Please type one of the commands above to begin!"
            )
        
        yield LlmResponse(
            partial=False,
            content=Content(
                role="model",
                parts=[Part.from_text(text=response_text)]
            )
        )

# Register the custom model with LLMRegistry
LLMRegistry.register(MockA2uiLlm)

# Create the Agent configuration
a2ui_agent = Agent(
    name="a2ui_agent",
    model="a2ui-mock-model",
    instruction=(
        "You are an A2UI compliant agent. "
        "You must generate chat responses. "
        "For UI actions, embed A2UI v0.9 JSON messages on their own lines starting with standard JSON structure."
    )
)
