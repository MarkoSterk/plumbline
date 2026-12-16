from typing import Any

PET = {"$ref": "#/components/schemas/Pet"}
JSON_PET = {"content": {"application/json": {"schema": PET}}}
PET_ID = {
    "name": "pet_id",
    "in": "path",
    "required": True,
    "schema": {"type": "integer"},
}

#: An API with the things that OpenAPI documents differ in.
OPEN_API_DOCUMENT: dict[str, Any] = {
    "openapi": "3.0.3",
    "info": {"title": "Pet store", "version": "1"},
    "servers": [{"url": "/v1"}],
    "tags": [{"name": "Pets", "description": "All about pets"}, {"name": "Unused"}],
    "security": [{"login": []}],
    "paths": {
        "/login": {
            "post": {
                "operationId": "login",
                "security": [],
                "requestBody": {
                    "content": {
                        "application/x-www-form-urlencoded": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "user": {"type": "string", "example": "ada"},
                                    "remember": {"type": "boolean"},
                                },
                            }
                        }
                    }
                },
            }
        },
        "/pets": {
            "get": {
                "tags": ["Pets"],
                "summary": "List pets",
                "parameters": [
                    {
                        "name": "kind",
                        "in": "query",
                        "required": True,
                        "schema": {"type": "array", "items": {"enum": ["cat", "dog"]}},
                    },
                    {"name": "page", "in": "query", "schema": {"default": 2}},
                    {
                        "name": "X-Trace",
                        "in": "header",
                        "description": "For the logs",
                        "schema": {"type": "string", "format": "uuid"},
                    },
                ],
            },
            "post": {"tags": ["Pets"], "summary": "Add a pet", "requestBody": JSON_PET},
        },
        "/pets/{pet_id}": {
            "parameters": [PET_ID],
            "delete": {"tags": ["Pets"], "summary": "Remove a pet"},
        },
        "/pets/{pet_id}/photo": {
            "parameters": [PET_ID],
            "put": {
                "tags": ["Pets", "Photos"],
                "summary": "Set the photo",
                "requestBody": {
                    "content": {
                        "multipart/form-data": {
                            "schema": {
                                "properties": {
                                    "caption": {"type": "string"},
                                    "photo": {"type": "string", "format": "binary"},
                                }
                            }
                        }
                    }
                },
            },
        },
    },
    "components": {
        "securitySchemes": {"login": {"type": "http", "scheme": "bearer"}},
        "schemas": {
            "Named": {
                "type": "object",
                "required": ["name"],
                "properties": {"name": {"type": "string", "minLength": 8}},
            },
            "Pet": {
                "allOf": [{"$ref": "#/components/schemas/Named"}],
                "properties": {
                    "id": {"type": "integer", "readOnly": True},
                    "age": {
                        "anyOf": [{"type": "integer", "minimum": 3}, {"type": "null"}],
                        "default": None,
                        "description": "In years.",
                    },
                    "weight": {"type": "number", "exclusiveMinimum": 0, "maximum": 0.5},
                    "born": {"type": "string", "format": "date"},
                    "parent": PET,
                    "children": {"type": "array", "items": PET},
                    "collar": {
                        "type": "object",
                        "properties": {"color": {"enum": ["red", "blue"]}},
                    },
                },
            },
        },
    },
}
