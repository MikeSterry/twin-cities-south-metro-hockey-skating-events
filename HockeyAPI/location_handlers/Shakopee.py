from enums.Event_Type import EventType
from handlers.FinnlyConnectHandler import FinnlyConnectHandler
from models.Address import Address
from models.Arena import Arena
from models.Cost import Cost


class Skakopee(FinnlyConnectHandler):
    def __init__(self):
        address = Address(street="1225 Fuller St S", city="Shakopee",
                          state="MN", zip_code="55379")
        super().__init__(
            arena=Arena("Shakopee Ice Center", address),
            open_skate_cost=Cost(11.00, "$11 resident, $16 nonresident. Included with membership."),
            developmental_hockey_cost=Cost(11.00, "$11 resident, $16 nonresident."),
            url="https://shakopeeice.finnlyconnect.com/schedule/137",
            event_types={
                "Open Skate": EventType.OPEN_SKATE,
                "Open Hockey": EventType.STICK_AND_PUCK,
                "Youth Open Hockey": EventType.STICK_AND_PUCK,
            },
        )
