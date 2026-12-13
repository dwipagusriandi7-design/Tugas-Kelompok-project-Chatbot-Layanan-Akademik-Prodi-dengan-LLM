from predict import predict_intent
print("Uji chatbot intent. Ketik 'keluar' untuk berhenti.")
while True:
    q=input("\nPertanyaan: ").strip()
    if q.lower()=="keluar": break
    for method in ("rule","cosine","logreg"):
        print(method, "=>", predict_intent(q,method))
