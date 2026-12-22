from desk.alerts import ALERTS, lookup, project

if __name__ == "__main__":
    row = dict(ALERTS["A7"], new_field="FAKE-NEW")
    print("源字段", sorted(row))
    print("筛选后允许交给模型的字段", project("A7", row))
    print("异常等级", project("A7", dict(row, level="FAKE-UNKNOWN")))
    print("工具返回给模型的数据和模型的回答", lookup("lin", "A7"))
    print("跨组", lookup("kai", "A7"))
