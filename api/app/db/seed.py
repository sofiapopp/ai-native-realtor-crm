from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.client import Client
from app.models.enums import (
    ClientStatus,
    InquiryStatus,
    InquiryType,
    ListingType,
    PropertyStatus,
    PropertyType,
    UserRole,
    UserStatus,
    ViewingStatus,
)
from app.models.inquiry import Inquiry
from app.models.property import Property
from app.models.user import User
from app.models.user_details import UserDetails
from app.models.viewing import Viewing


DEMO_PASSWORD = "Password123!"


def get_or_create_user(
    db: Session,
    *,
    email: str,
    role: UserRole,
    first_name: str,
    last_name: str,
    phone: int,
) -> User:
    user = db.scalar(
        select(User).where(User.email == email)
    )

    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            role=role.value,
            status=UserStatus.ACTIVE.value,
        )
        db.add(user)
        db.flush()

        print(f"Created user: {email}")
    else:
        print(f"User already exists: {email}")

    details = db.scalar(
        select(UserDetails).where(
            UserDetails.user_id == user.id
        )
    )

    if details is None:
        details = UserDetails(
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
        )
        db.add(details)

        print(f"Created user details: {email}")

    return user


def get_or_create_client(
    db: Session,
    *,
    first_name: str,
    last_name: str,
    phone: int,
    email: str,
    notes: str | None = None,
) -> Client:
    client = db.scalar(
        select(Client).where(
            Client.phone == phone
        )
    )

    if client is None:
        client = Client(
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            email=email,
            notes=notes,
            status=ClientStatus.ACTIVE.value,
        )
        db.add(client)
        db.flush()

        print(
            f"Created client: "
            f"{first_name} {last_name}"
        )
    else:
        print(
            f"Client already exists: "
            f"{first_name} {last_name}"
        )

    return client


def get_or_create_property(
    db: Session,
    *,
    title: str,
    property_type: PropertyType,
    listing_type: ListingType,
    city: str,
    street: str,
    building_number: str,
    apartment_number: str | None,
    price: Decimal,
    area: Decimal,
    rooms: int | None,
    description: str | None = None,
) -> Property:
    query = select(Property).where(
        Property.city == city,
        Property.street == street,
        Property.building_number == building_number,
    )

    if apartment_number is None:
        query = query.where(
            Property.apartment_number.is_(None)
        )
    else:
        query = query.where(
            Property.apartment_number
            == apartment_number
        )

    property_record = db.scalar(query)

    if property_record is None:
        property_record = Property(
            title=title,
            property_type=property_type.value,
            listing_type=listing_type.value,
            city=city,
            street=street,
            building_number=building_number,
            apartment_number=apartment_number,
            price=price,
            area=area,
            rooms=rooms,
            status=PropertyStatus.AVAILABLE.value,
            description=description,
        )
        db.add(property_record)
        db.flush()

        print(f"Created property: {title}")
    else:
        print(f"Property already exists: {title}")

    return property_record


def get_or_create_inquiry(
    db: Session,
    *,
    client: Client,
    property_record: Property,
    manager: User,
    inquiry_type: InquiryType,
    message: str,
) -> Inquiry:
    inquiry = db.scalar(
        select(Inquiry).where(
            Inquiry.client_id == client.id,
            Inquiry.property_id == property_record.id,
            Inquiry.manager_id == manager.id,
            Inquiry.type == inquiry_type.value,
        )
    )

    if inquiry is None:
        inquiry = Inquiry(
            client_id=client.id,
            property_id=property_record.id,
            manager_id=manager.id,
            type=inquiry_type.value,
            status=InquiryStatus.NEW.value,
            message=message,
        )
        db.add(inquiry)
        db.flush()

        print(
            f"Created inquiry for client "
            f"{client.first_name} {client.last_name}"
        )
    else:
        print(
            f"Inquiry already exists for client "
            f"{client.first_name} {client.last_name}"
        )

    return inquiry


def get_or_create_viewing(
    db: Session,
    *,
    inquiry: Inquiry,
    realtor: User,
    scheduled_at: datetime,
    notes: str | None = None,
) -> Viewing:
    viewing = db.scalar(
        select(Viewing).where(
            Viewing.inquiry_id == inquiry.id,
            Viewing.realtor_id == realtor.id,
        )
    )

    if viewing is None:
        viewing = Viewing(
            inquiry_id=inquiry.id,
            realtor_id=realtor.id,
            scheduled_at=scheduled_at,
            status=ViewingStatus.SCHEDULED.value,
            notes=notes,
        )
        db.add(viewing)

        inquiry.status = (
            InquiryStatus.VIEWING_SCHEDULED.value
        )

        print(
            f"Created viewing for inquiry "
            f"{inquiry.id}"
        )
    else:
        print(
            f"Viewing already exists for inquiry "
            f"{inquiry.id}"
        )

    return viewing


def seed_database() -> None:
    with SessionLocal() as db:
        try:
            admin = get_or_create_user(
                db,
                email="admin@example.com",
                role=UserRole.ADMIN,
                first_name="Anna",
                last_name="Administrator",
                phone=380671110001,
            )

            manager = get_or_create_user(
                db,
                email="manager@example.com",
                role=UserRole.MANAGER,
                first_name="Maria",
                last_name="Koval",
                phone=380671110002,
            )

            realtor = get_or_create_user(
                db,
                email="realtor@example.com",
                role=UserRole.REALTOR,
                first_name="Oleh",
                last_name="Boiko",
                phone=380671110003,
            )

            first_client = get_or_create_client(
                db,
                first_name="Iryna",
                last_name="Koval",
                phone=380501112233,
                email="iryna.koval@example.com",
                notes="Looking for an apartment to buy.",
            )

            second_client = get_or_create_client(
                db,
                first_name="Andrii",
                last_name="Melnyk",
                phone=380501112244,
                email="andrii.melnyk@example.com",
                notes="Interested in a long-term rental.",
            )

            first_property = get_or_create_property(
                db,
                title="Two-bedroom apartment in the city center",
                property_type=PropertyType.APARTMENT,
                listing_type=ListingType.SALE,
                city="Lviv",
                street="Shevchenka",
                building_number="25",
                apartment_number="14",
                price=Decimal("95000.00"),
                area=Decimal("64.50"),
                rooms=2,
                description="Renovated apartment.",
            )

            second_property = get_or_create_property(
                db,
                title="House in the suburbs",
                property_type=PropertyType.HOUSE,
                listing_type=ListingType.RENT,
                city="Lviv",
                street="Lisova",
                building_number="8",
                apartment_number=None,
                price=Decimal("1200.00"),
                area=Decimal("145.00"),
                rooms=5,
                description=(
                    "Spacious house "
                    "with a private yard."
                ),
            )

            first_inquiry = get_or_create_inquiry(
                db,
                client=first_client,
                property_record=first_property,
                manager=manager,
                inquiry_type=InquiryType.VIEWING_REQUEST,
                message=(
                    "The client wants to view "
                    "the apartment in the next few days."
                ),
            )

            second_inquiry = get_or_create_inquiry(
                db,
                client=second_client,
                property_record=second_property,
                manager=manager,
                inquiry_type=InquiryType.RENT,
                message=(
                    "Please clarify the terms "
                    "of the long-term rental."
                ),
            )

            now = datetime.now(UTC)

            get_or_create_viewing(
                db,
                inquiry=first_inquiry,
                realtor=realtor,
                scheduled_at=now + timedelta(days=1),
                notes=(
                    "Call the client "
                    "one hour before the viewing."
                ),
            )

            get_or_create_viewing(
                db,
                inquiry=second_inquiry,
                realtor=realtor,
                scheduled_at=now + timedelta(days=2),
                notes="Confirm parking availability.",
            )

            db.commit()

            print()
            print("Database seed completed successfully.")
            print()
            print("Demo credentials:")
            print("admin@example.com / Password123!")
            print("manager@example.com / Password123!")
            print("realtor@example.com / Password123!")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_database()