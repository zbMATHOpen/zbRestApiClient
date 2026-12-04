from zbmath_client import get_zbmath_client


def main() -> None:
    with get_zbmath_client(version=1)() as client:
        # get info about author endpoints
        print(client.author.info())

        # author by zbmath code
        print(client.author.get("noether.emmy"))

        # search for author using zbmath query syntax
        search_result = client.author.search(
            "au:noether",
            results_per_page=10,
        )
        print(search_result)

        # use iter_search
        for author in client.author.iter_search("au:noether", max_results=3):
            print(f"code = {author.code}, name = {author.name}")

        # structured search
        structured_search_result = client.author.structured_search(
            author_name="noether",
            results_per_page=10,
        )
        print(structured_search_result)

        # use iter_structured_search
        for author in client.author.iter_structured_search(
            author_name="noether",
            max_results=3,
        ):
            print(f"code = {author.code}, name = {author.name}")


if __name__ == "__main__":
    main()
