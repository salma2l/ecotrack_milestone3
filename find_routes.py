from main import app

print("Available Routes:")
print("="*60)
for rule in app.url_map.iter_rules():
    print(f"{rule.methods} -> {rule.rule}")
print("="*60)

