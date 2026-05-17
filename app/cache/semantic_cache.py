class SemanticCache:
    def __init__(self):
        self.cache = {}

    async def lookup(self, query):
        return self.cache.get(query)

    async def store(self, query, response):
        self.cache[query] = response
