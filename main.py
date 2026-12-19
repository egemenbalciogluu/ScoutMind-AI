from company import ScoutMindCompany


def main():

    print("=" * 60)
    print("SCOUTMIND AI")
    print("Football Recruitment Intelligence")
    print("=" * 60)

    request = input(
        "\nEnter your recruitment request:\n> "
    )

    company = ScoutMindCompany()

    result = company.run(request)

    print("\n" + "=" * 60)
    print("EXECUTIVE RECRUITMENT REPORT")
    print("=" * 60)

    print(result["report"])

    if not result["candidates"].empty:

        columns = [
            "rank",
            "player",
            "team",
            "age",
            "market_value_in_eur",
            "SMI"
        ]

        print(
            result["candidates"][columns]
            .to_string(index=False)
        )

    print("\nOperation status:", result["status"])
    print("Run ID:", result["run_id"])


if __name__ == "__main__":
    main()
