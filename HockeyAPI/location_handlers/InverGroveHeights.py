from enums.Event_Type import EventType
from handlers.FinnlyConnectHandler import FinnlyConnectHandler
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost


class InverGroveHeights(FinnlyConnectHandler):
    def __init__(self):
        address = Address(street="8055 Barbara Ave", city="Inver Grove Heights",
                          state="MN", zip_code="55077")
        super().__init__(
            arena=Arena("Veterans Memorial Community Center", address),
            open_skate_cost=Cost(7.00),
            developmental_hockey_cost=Cost(7.00, "Full gear required."),
            url="https://igh.finnlyconnect.com/schedule/879",
            event_types={
                "Open Public Skating": EventType.OPEN_SKATE,
                "55+ Open Public Skating": EventType.OPEN_SKATE,
                "Stick & Puck": EventType.STICK_AND_PUCK,
            },
        )
