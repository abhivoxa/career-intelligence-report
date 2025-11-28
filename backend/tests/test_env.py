from backend.core.config.settings import settings

def main():
    print("Supabase URL:",settings.SUPABASE_URL)
    print("Service key starts with:",settings.SUPABASE_SERVICE_ROLE_KEY[:8])
    print("Database URL:", settings.DATABASE_URL)


if __name__ == "__main__":
    main()