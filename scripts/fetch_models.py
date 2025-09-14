# Pre-download popular models into rembg cache by creating sessions once.
from rembg import new_session

for name in ["u2net", "u2netp", "u2net_human_seg", "isnet-general-use", "isnet-anime"]:
    try:
        print(f"Fetching model: {name} ...")
        new_session(name)
        print(f"OK: {name}")
    except Exception as e:
        print(f"Failed: {name} -> {e}")
print("Done.")
