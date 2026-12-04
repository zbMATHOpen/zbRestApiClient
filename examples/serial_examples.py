from zbmath_client import get_zbmath_client


def main() -> None:
    with get_zbmath_client(version=1)() as client:
        # get info about serial endpoints
        print(client.serial.info())

        # serial by zbmath code
        print(client.serial.get("3191"))

        # search for journals using zbmath query syntax
        search_result = client.serial.search(
            "Algebra",
            results_per_page=10,
        )
        print(search_result)

        # use iter_search
        for serial in client.serial.iter_search(
            "Algebra",
            max_results=3
        ):
            print(f"serial title = {serial.title}")

        # structured search
        structured_search_result = client.serial.structured_search(
            title="Algebra",
            results_per_page=10,
        )
        print(structured_search_result)

        # use iter_structured_search
        for serial in client.serial.iter_structured_search(
            title="Algebra",
            max_results=3,
        ):
            print(f"serial title = {serial.title}")


if __name__ == "__main__":
    main()
