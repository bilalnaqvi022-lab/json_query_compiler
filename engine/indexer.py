class Indexer:
    def __init__(self):
        self.indexes = {}

    def build_index(self, collection_name, items, field):
        key = f"{collection_name}.{field}"

        index = {}

        for item in items:
            value = item.get(field)

            if value not in index:
                index[value] = []

            index[value].append(item)

        self.indexes[key] = index

    def lookup(self, collection_name, field, value):
        key = f"{collection_name}.{field}"

        if key not in self.indexes:
            return None

        return self.indexes[key].get(value, [])