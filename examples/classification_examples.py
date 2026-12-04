from zbmath_client import get_zbmath_client


def main() -> None:
    with get_zbmath_client(version=1)() as client:
        # get info about classification endpoints
        print(client.classification.info())

        # classification by zbmath code
        print(client.classification.get("05C10"))

        # search for msc classes using zbmath query syntax
        search_result = client.classification.search(
            "any:05",
            results_per_page=10,
        )
        print(search_result)

        # use iter_search
        for msc in client.classification.iter_search(
            "any:05",
            max_results=3
        ):
            print(f"msc code = {msc.code}")

        # structured search
        structured_search_result = client.classification.structured_search(
            description="Algebra",
            results_per_page=10,
        )
        print(structured_search_result)

        # use iter_structured_search
        for msc in client.classification.iter_structured_search(
            description="Algebra",
            max_results=3,
        ):
            print(f"msc code = {msc.code}")


if __name__ == "__main__":
    main()
