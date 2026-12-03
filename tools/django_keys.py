# Which "endpoint" a Django request belongs to. For Wagtail pages, the page type is used,
# because every Wagtail page is served by the same view.
def key_for(request):
    rm = getattr(request, "resolver_match", None)
    if rm is None:
        try:
            from django.urls import resolve
            rm = resolve(request.path_info)
        except Exception:
            return "unknown"
    name = rm.view_name or rm._func_path
    if name in ("wagtail_serve", "wagtail.views.serve"):
        try:
            from wagtail.models import Site, Page
            site = Site.find_for_request(request)
            root = site.root_page.url_path.rstrip("/") if site else "/home"
            parts = [p for p in request.path.split("/") if p]
            for cut in range(len(parts), -1, -1):
                url_path = root + "/" + "".join(p + "/" for p in parts[:cut])
                page = Page.objects.filter(url_path=url_path).first()
                if page is not None:
                    k = "page:" + page.specific_class.__name__
                    return k if cut == len(parts) else k + ":route"
        except Exception:
            pass
    return name
