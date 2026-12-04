from zbmath_client import get_zbmath_client


def main() -> None:
    with get_zbmath_client(version=1)() as client:
        # get info about software endpoints
        print(client.software.info())

        # software by zbmath code
        print(client.software.get("1091"))

        # search for software using zbmath query syntax
        search_result = client.software.search(
            "Algebra",
            results_per_page=10,
        )
        print(search_result)

        # use iter_search
        for software in client.software.iter_search(
            "Algebra",
            max_results=3
        ):
            print(f"software name = {software.name}")

        # structured search
        structured_search_result = client.software.structured_search(
            description="Algebra",
            results_per_page=10,
        )
        print(structured_search_result)

        # use iter_structured_search
        for software in client.software.iter_structured_search(
            description="Algebra",
            max_results=3,
        ):
            print(f"software name = {software.name} {software.id}")


if __name__ == "__main__":
    main()
