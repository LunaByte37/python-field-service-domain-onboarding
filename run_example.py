import os

from field_service import WorkOrder, onboard_sending_domain, send_technician_follow_up
from infrai_client import InfraiClient


def main() -> None:
    client = InfraiClient()
    domain = os.environ["FIELD_SERVICE_DOMAIN"]
    print(onboard_sending_domain(client, domain))
    order = WorkOrder("WO-1042", os.environ["CUSTOMER_EMAIL"],
                      ["https://photos.example/WO-1042/front.jpg"], "complete",
                      "The replacement valve is installed and tested.")
    print(send_technician_follow_up(client, order))


if __name__ == "__main__":
    main()
