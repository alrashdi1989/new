import snapext
from gallery_dl import extractor
from gallery_dl.extractor.common import Message
snapext.register()

for u in ["allfaisal9", "q_uq"]:
    try:
        ex = extractor.find("snapfull:" + u)
        ex.config("sections", "story,highlights,spotlight")
        urls = 0; status = "ok"
        for msg in ex:
            if msg[0] == Message.Url:
                urls += 1
        print(f"snapfull:{u} -> {urls} media URLs yielded")
    except Exception as e:
        print(f"snapfull:{u} -> ERR {e!r}")
