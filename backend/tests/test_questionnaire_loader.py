from backend.services.questionnaire.loader import QuestionnaireService

def main():
    q=QuestionnaireService.load()
    print("Metadata:",q.metadata)
    print("Domains:", [d.id for d in q.domains])
    print("Questions:", [item.id for item in q.questions])
    print("SJT scenarios:", [s.id for s in q.sjt])


if __name__ == "__main__":
    main()