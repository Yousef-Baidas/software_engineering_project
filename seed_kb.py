"""Load sample knowledge base entries so the chatbot has content to answer from.

This sets up a fake online store ("BrightCart") with common customer service
policies. Run it once with Qdrant running: python seed_kb.py
"""

import kb


ENTRIES = [

    "BrightCart is an online store that sells electronics, home goods, and accessories. We ship across the country and offer customer support seven days a week.",

    "Items can be returned within 30 days of delivery for a full refund, as long as they are unused and in their original packaging. You can start a return from the Orders page in your account or by contacting support.",

    "Refunds are issued to the original payment method within 5 to 7 business days after we receive and inspect the returned item.",

    "If an item arrives damaged or defective, contact support within 30 days for a free replacement or a full refund. Sending photos of the damage helps us process the claim faster.",

    "Standard shipping takes 3 to 5 business days and is free on orders over $50. Express shipping takes 1 to 2 business days for a flat fee of $9.99.",

    "We currently ship within the country only. International shipping is not available at this time.",

    "Once an order ships we email a tracking number. You can also track any order from the Orders page in your account.",

    "Orders can be cancelled or changed any time before they ship. After an order has shipped it cannot be changed, but it can be returned once delivered.",

    "We accept Visa, Mastercard, American Express, and PayPal. Payment is taken at the time the order is placed.",

    "Electronics come with a one-year manufacturer warranty covering defects in materials and workmanship. The warranty does not cover accidental damage.",

    "You can reset your password using the 'Forgot password' link on the login page. For other account problems, contact customer support.",

    "Customer support is open from 9am to 6pm, Monday to Saturday. You can reach us by email at support@brightcart.example or through live chat on the website.",

    "If an item is out of stock you can join the waitlist on the product page and we will email you when it returns. Restocks usually arrive within two weeks.",

]


def main():

    existing = [c.name for c in kb.client.get_collections().collections]

    if kb.COLLECTION in existing:

        kb.client.delete_collection(kb.COLLECTION)

    for entry in ENTRIES:

        kb.add_entry(entry)

    print(f"Loaded {len(ENTRIES)} knowledge base entries into '{kb.COLLECTION}'.")


if __name__ == "__main__":

    main()
