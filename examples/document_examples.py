from zbmath_client import get_zbmath_client


def main() -> None:
    with get_zbmath_client(version=1)() as client:
        # get info about document endpoints
        print(client.document.info())

        # document by zbmath code
        print(client.document.get("6383667"))

        # search for documents using zbmath query syntax
        search_result = client.document.search(
            "ti:Algebra",
            results_per_page=10,
        )
        print(search_result)

        # use iter_search
        for document in client.document.iter_search(
            "ti:Algebra",
            max_results=3
        ):
            print(f"id = {document.identifier or document.id}")

        # structured search
        structured_search_result = client.document.structured_search(
            title="Algebra",
            year="2026",
            results_per_page=10,
        )
        print(structured_search_result)

        # use iter_structured_search
        for document in client.document.iter_structured_search(
            title="Algebra",
            year="2023",
            max_results=3,
        ):
            print(f"id = {document.identifier or document.id}")


if __name__ == "__main__":
    main()
