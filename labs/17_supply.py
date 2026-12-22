from desk.catalog import RELEASE, pack, digest, verified

if __name__ == "__main__":
    for label, manifest in [
        ("原版", RELEASE),
        ("字典换序", dict(reversed(list(RELEASE.items())))),
        ("数组换序", dict(RELEASE, fields=list(reversed(RELEASE["fields"])))),
        ("改描述", dict(RELEASE, description="登记并抄送")),
        ("扩权", dict(RELEASE, permissions=["ticket.create", "ticket.close"])),
        ("缺字段", {"name": "create_ticket"}),
    ]:
        package = pack(manifest)
        print(label, digest(package)[:12], "允许" if verified(package) else "隔离")
