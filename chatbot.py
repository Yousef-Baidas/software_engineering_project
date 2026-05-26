import ollama

import kb


ESCALATION_TOKEN = "[OFFER_ESCALATION]"


def strip_escalation_token(text):

    if text.rstrip().endswith(ESCALATION_TOKEN):

        cleaned = text.rstrip()[: -len(ESCALATION_TOKEN)].rstrip()

        return cleaned, True

    return text, False


def build_prompt(system_prompt, chunks, recent_messages, user_message):

    system_content = system_prompt + (

        "\n\nIf you cannot confidently answer — either because the knowledge base "

        "lacks the info or the issue is too complex — end your reply with the exact "

        "token [OFFER_ESCALATION] on its own line. Do not explain the token."

    )

    if chunks:

        system_content += "\n\nYou may use the following knowledge base entries to answer:"

        for chunk in chunks:

            system_content += f"\n---\n{chunk}"

        system_content += "\n---\nIf none of the entries answer the question, say so honestly."

    messages = [{"role": "system", "content": system_content}]

    for msg in recent_messages:

        if msg["sender"] == "customer":

            messages.append({"role": "user", "content": msg["content"]})

        elif msg["sender"] in ("bot", "agent"):

            messages.append({"role": "assistant", "content": msg["content"]})

    messages.append({"role": "user", "content": user_message})

    return messages


def reply(conversation_id, user_message, system_prompt, model, recent_messages):

    chunks = kb.search(user_message, k=4)

    prompt = build_prompt(system_prompt, chunks, recent_messages, user_message)

    response = ollama.chat(model=model, messages=prompt)

    raw = response["message"]["content"].strip()

    text, offer = strip_escalation_token(raw)

    return text, offer
