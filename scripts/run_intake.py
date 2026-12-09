import os

from src.infrai_client import InfraiClient
from src.legal_mailer import MatterIntake, deliver_signed_document, onboard_sending_domain


def main() -> None:
    domain = os.environ["LEGAL_SENDING_DOMAIN"]
    recipient = os.environ["MATTER_RECIPIENT"]
    client = InfraiClient()
    print(onboard_sending_domain(client, domain))
    matter = MatterIntake("MAT-1042", recipient, "Jordan Lee", "2026-11-14")
    print(deliver_signed_document(client, matter))


if __name__ == "__main__":
    main()
