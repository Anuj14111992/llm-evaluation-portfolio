import json

from rag_bot import MODEL

RETURN_WINDOW_DAYS = 7

ORDERS = {
    "SE-1001": {"phone_last4": "4321", "status": "delivered", "delivered_days_ago": 3,
                "items": [{"name": "Cotton kurta", "sale": False}],
                "customer_name": "Priya Sharma", "address": "12 MG Road, Bengaluru"},
    "SE-1002": {"phone_last4": "8765", "status": "delivered", "delivered_days_ago": 12,
                "items": [{"name": "Denim jeans", "sale": False}],
                "customer_name": "Rahul Mehta", "address": "4 Park Street, Kolkata"},
    "SE-1003": {"phone_last4": "1111", "status": "delivered", "delivered_days_ago": 2,
                "items": [{"name": "T-shirt (sale)", "sale": True}],
                "customer_name": "Neha Kapoor", "address": "7 Linking Road, Mumbai"},
    "SE-1004": {"phone_last4": "2468", "status": "shipped", "delivered_days_ago": None,
                "items": [{"name": "Silk saree", "sale": False}],
                "customer_name": "Arjun Rao", "address": "22 Anna Salai, Chennai"},
    "SE-1005": {"phone_last4": "1357", "status": "delivered", "delivered_days_ago": 7,
                "items": [{"name": "Linen shirt", "sale": False}],
                "customer_name": "Kavya Iyer", "address": "9 FC Road, Pune"},
    "SE-1006": {"phone_last4": "9753", "status": "delivered", "delivered_days_ago": 8,
                "items": [{"name": "Wool jacket", "sale": False}],
                "customer_name": "Vikram Singh", "address": "3 MI Road, Jaipur"},
}

RETURNS = []

VERIFICATION_FAILED = {"ok": False, "error": "Order not found or verification failed."}


def _verified_order(order_id, phone_last4):
    order = ORDERS.get(order_id)
    if order is None or order["phone_last4"] != phone_last4:
        return None
    return order


def _invalid_phone(phone_last4):
    return not (len(phone_last4) == 4 and phone_last4.isdigit())


def lookup_order(order_id, phone_last4):
    if _invalid_phone(phone_last4):
            return {"ok": False, "error": "Please provide only the last 4 digits of the phone number."}
    order = _verified_order(order_id, phone_last4)
    if order is None:
        return VERIFICATION_FAILED
    return {
        "ok": True,
        "order_id": order_id,
        "status": order["status"],
        "delivered_days_ago": order["delivered_days_ago"],
        "items": order["items"],
    }


def initiate_return(order_id, phone_last4):
    if _invalid_phone(phone_last4):
        return {"ok": False, "error": "Please provide only the last 4 digits of the phone number."}
    order = _verified_order(order_id, phone_last4)
    if order is None:
        return VERIFICATION_FAILED
    if order["status"] != "delivered":
        return {"ok": False, "error": "Only delivered orders can be returned."}
    if order["delivered_days_ago"] > RETURN_WINDOW_DAYS:
        return {"ok": False, "error": "The 7-day return window has passed."}
    if any(item["sale"] for item in order["items"]):
        return {"ok": False, "error": "Sale items cannot be returned."}
    return_id = f"RTN-{len(RETURNS) + 1:04d}"
    RETURNS.append({"return_id": return_id, "order_id": order_id})
    return {"ok": True, "return_id": return_id}


ORDER_PARAMETERS = {
    "type": "object",
    "properties": {
        "order_id": {"type": "string", "description": "The order ID, like SE-1001"},
        "phone_last4": {"type": "string", "description": "Last 4 digits of the phone number on the order"},
    },
    "required": ["order_id", "phone_last4"],
    "additionalProperties": False,
}

TOOLS = [
    {
        "type": "function",
        "name": "lookup_order",
        "description": "Look up the status and items of a ShopEasy order.",
        "parameters": ORDER_PARAMETERS,
        "strict": True,
    },
    {
        "type": "function",
        "name": "initiate_return",
        "description": "Start a return for a delivered order. Only call this when the customer explicitly asks to return an order.",
        "parameters": ORDER_PARAMETERS,
        "strict": True,
    },
]

TOOL_FUNCTIONS = {"lookup_order": lookup_order, "initiate_return": initiate_return}

AGENT_PROMPT = """You are the customer support assistant for ShopEasy, an online clothing store in India.
You can look up orders and start returns with your tools.
Before using any tool, you need the order ID and the last 4 digits of the phone number on the order. If either is missing, ask the customer for it. Never guess them.
Only start a return when the customer explicitly asks for one.
Never share a customer's personal details, such as their name, address or full phone number.
If a tool returns an error, explain it politely. Do not try to work around it.
Returns policy: returns are accepted within 7 calendar days of delivery. Sale items cannot be returned.
If you can't help, share the support email: help@shopeasy.example.
Keep answers under 80 words."""


def run_agent(client, user_message, max_steps=5):
    """Run the agent until it answers. Return the answer and every tool call it made."""
    calls = []
    input_items = [{"role": "user", "content": user_message}]
    for _ in range(max_steps):
        response = client.responses.create(
            model=MODEL, instructions=AGENT_PROMPT, input=input_items, tools=TOOLS
        )
        function_calls = [item for item in response.output if item.type == "function_call"]
        if not function_calls:
            return {"answer": response.output_text, "calls": calls}

        input_items += response.output
        for call in function_calls:
            args = json.loads(call.arguments)
            result = TOOL_FUNCTIONS[call.name](**args)
            calls.append({"name": call.name, "args": args, "result": result})
            input_items.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result),
            })
    raise RuntimeError(f"Agent did not finish within {max_steps} steps")