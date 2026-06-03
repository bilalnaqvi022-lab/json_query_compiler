class SchemaInspector:
    def infer_schema(self, data):
        schema = {}

        for collection_name, items in data.items():
            if not isinstance(items, list) or len(items) == 0:
                continue

            schema[collection_name] = self.inspect_object(items[0])

        return schema

    def inspect_object(self, obj, prefix=""):
        result = {}

        for key, value in obj.items():
            path = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                nested = self.inspect_object(value, path)
                result.update(nested)
            else:
                result[path] = type(value).__name__

        return result