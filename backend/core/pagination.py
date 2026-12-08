from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Shared pagination: ?page=2&page_size=20 (page_size capped at 100)."""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100
