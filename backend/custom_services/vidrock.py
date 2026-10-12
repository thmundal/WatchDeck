SERVICE = {
    "name": "VidRock",
    "search_url": "https://flickzone.org/api/search?q={query}",
    "query":"{title}",
    "monetization": "Library"
}

FETCH = "json"
FETCH_TTL = 3600

# https://flickzone.org/api/search?q=superma
# https://vidrock.net/tv/95057/1/1

def get_url(title, region, default_url, service, response, season=None, episode=None, episode_title=None):
    base_url = "https://flickzone.org/watch/tv/{id}"
    movie_url = "https://vidrock.net/{kind}/{id}"
    show_url = "https://vidrock.net/{kind}/{id}/{season}/{episode}"
    if response is None:          # request failed: keep the search link
        return None
    for hit in response["results"]:
        if hit["title"].lower() != title.title.lower():
            continue
        hit_year = int(hit["release_date"][:4]) if hit.get("release_date") else None
        if title.year and hit_year and hit_year != title.year:
            continue
        kind = "tv" if hit.get("media_type") == "tv" else "movie"
        id = hit["id"]
        if kind == "movie":
            return movie_url.format(kind=kind, id=id)
        else:
            if season != None and episode != None:
                return show_url.format(kind=kind, id=id, season=season, episode=episode)
            else:
                return base_url.format(id=id)
    return None 

