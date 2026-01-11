from metadata_utils import get_supported_tags

tags = get_supported_tags()
print(f"Supported tags count: {len(tags)}")
print(f"First 5 tags: {tags[:5]}")
