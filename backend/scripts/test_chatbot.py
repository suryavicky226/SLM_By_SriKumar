from app.services.legal_chatbot import LegalChatbot


bot = LegalChatbot()

while True:

    q = input("\nQuestion: ")

    if q.lower() == "exit":
        break

    print("\nSearching legal database...\n")

    answer = bot.ask(q)

    print(answer)