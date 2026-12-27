from aiogram.fsm.state import State, StatesGroup

class OrderForm(StatesGroup):
    name = State()
    service = State()
    description = State()
    budget = State()
    specs = State()
    deadline = State()
    contact = State()
    confirm = State()

class AdminStates(StatesGroup):
    broadcast_text = State()
    broadcast_confirm = State()
