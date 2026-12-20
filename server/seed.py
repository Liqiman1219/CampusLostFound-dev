"""演示数据脚本：python -m server.seed [--reset]。

--reset 会先清空所有表再重建；不加参数时若已有用户则直接退出。
作者：李其蔓 2024214355（班级号 13002403）
"""
import argparse
from datetime import timedelta

from sqlalchemy import select

from server.app import create_app
from server.app.db import Base
from server.app.models import Admin, Category, Claim, Clue, Item, Member, utcnow
from server.app.security import hash_password


def seed(reset: bool = False) -> None:
    app = create_app()
    engine = app.state.engine
    SessionLocal = app.state.SessionLocal
    if reset:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)

    db = SessionLocal()
    try:
        if db.scalars(select(Member)).first() or db.scalars(select(Admin)).first():
            print("已有数据，未做改动（需要重建请加 --reset）")
            return

        now = utcnow()

        admin = Admin(username="admin", password_hash=hash_password("admin123"), nickname="李其蔓", phone="13002403")
        chenlu = Member(username="chenlu", password_hash=hash_password("member123"), nickname="陈露", phone="13800001001")
        sunhao = Member(username="sunhao", password_hash=hash_password("member123"), nickname="孙浩", phone="13800001002")
        zhouyi = Member(username="zhouyi", password_hash=hash_password("member123"), nickname="周怡", phone="13800001003")
        db.add_all([admin, chenlu, sunhao, zhouyi])
        db.commit()

        cats = {}
        for idx, name in enumerate(["证件卡类", "电子设备", "书籍资料", "钥匙锁具", "雨伞水杯", "其他"]):
            c = Category(name=name, sort_order=idx)
            db.add(c)
            cats[name] = c
        db.commit()

        def add_item(owner, item_type, title, desc, cat, loc, days_ago, status="published", happened_days_ago=None):
            item = Item(
                type=item_type,
                title=title,
                description=desc,
                category_id=cats[cat].id,
                location=loc,
                happened_at=(now - timedelta(days=happened_days_ago or days_ago)).date(),
                status=status,
                owner_id=owner.id,
                created_at=now - timedelta(days=days_ago, hours=days_ago % 5),
                updated_at=now - timedelta(days=days_ago),
            )
            db.add(item)
            db.commit()
            return item

        i1 = add_item(chenlu, "found", "拾到一张校园一卡通（尾号 3721）", "在二教学楼 201 教室靠窗第三排座位下捡到，卡面姓名已打码，可凭身份证后四位认领。", "证件卡类", "二教学楼 201 教室", 1)
        i2 = add_item(sunhao, "found", "图书馆三楼拾到黑色雨伞", "长柄黑色雨伞，伞套已丢失，伞柄上贴有一张写有「2024」的标签。", "雨伞水杯", "图书馆三楼自修区", 2)
        i3 = add_item(zhouyi, "lost", "丢失 AirPods Pro 充电盒（贴有猫贴纸）", "白色充电盒，盒盖贴着一只橘猫贴纸，耳机还在里面。可能落在运动场东门看台附近。", "电子设备", "运动场东门", 2)
        i4 = add_item(chenlu, "found", "拾获蓝色小米手环一只", "食堂二楼洗手池台面捡到，腕带为浅蓝色，屏幕能正常点亮。", "电子设备", "三食堂二楼", 3)
        i5 = add_item(sunhao, "lost", "丢失《线性代数》教材（内夹笔记）", "同济第六版，扉页写有姓名，书里夹着两页手写笔记，期中复习要用，望拾到的同学联系。", "书籍资料", "综合楼 305 教室", 4)
        i6 = add_item(zhouyi, "lost", "钥匙串丢失：带 U 盘", "一共三把钥匙，挂着一个银色 U 盘和橙色钥匙扣。下午在实验楼 B 座三楼活动过。", "钥匙锁具", "实验楼 B 座", 5)
        i7 = add_item(chenlu, "found", "拾到学生证：姓名 孙浩", "在一教一楼大厅台阶旁捡到，证件完好，已联系到本人确认认领。", "证件卡类", "第一教学楼", 6, status="claiming")
        i8 = add_item(sunhao, "found", "拾到一副黑框眼镜", "图书馆二楼自习桌上落下的黑框眼镜，度数较高，已确认归还失主。", "其他", "图书馆二楼", 8, status="completed")
        i9 = add_item(zhouyi, "lost", "丢失银灰色保温杯", "杯身细长，杯盖有白色硅胶圈，杯底贴着写有名字的胶带，已在同学帮助下取回。", "雨伞水杯", "综合楼一楼大厅", 9, status="completed")
        i10 = add_item(sunhao, "lost", "丢失粉色学生卡套（已找到，下架）", "粉色卡套，里面是借书证，内容已由本人找回，本启事下架。", "证件卡类", "校医院门口", 10, status="closed")
        i11 = add_item(chenlu, "found", "篮球场边的帆布托特包（内含速写本）", "米白色帆布包，里面有一本 A5 速写本和两支铅笔，已交至体育馆值班室，失主可凭描述认领。", "书籍资料", "东区篮球场", 3)

        # 认领申请：i7 已通过（启事处于认领中）；i8、i9 已完成；i1/i3/i11 待处理；i4 有一条被驳回
        c7 = Claim(item_id=i7.id, applicant_id=sunhao.id, note="这是我丢失的学生证，学号 2024214355，可到现场核对", status="approved",
                   created_at=now - timedelta(days=6, hours=2), decided_at=now - timedelta(days=5, hours=20))
        c8 = Claim(item_id=i8.id, applicant_id=zhouyi.id, note="黑框眼镜是我的，左镜腿有一点掉漆", status="completed",
                   created_at=now - timedelta(days=7), decided_at=now - timedelta(days=6))
        c9 = Claim(item_id=i9.id, applicant_id=sunhao.id, note="保温杯是我在综合楼大厅落下的", status="completed",
                   created_at=now - timedelta(days=8), decided_at=now - timedelta(days=7))
        c1 = Claim(item_id=i1.id, applicant_id=zhouyi.id, note="学号末四位是 3721，可能是我的卡", status="pending",
                   created_at=now - timedelta(hours=20))
        c3 = Claim(item_id=i3.id, applicant_id=chenlu.id, note="今天在运动场东门捡到了一只白色耳机盒，盒盖有猫贴纸", status="pending",
                   created_at=now - timedelta(hours=15))
        c11 = Claim(item_id=i11.id, applicant_id=zhouyi.id, note="托特包是我的，速写本第一页画的是图书馆", status="pending",
                    created_at=now - timedelta(hours=9))
        c4 = Claim(item_id=i4.id, applicant_id=zhouyi.id, note="我前段时间也丢了手环，想确认一下", status="rejected",
                   created_at=now - timedelta(days=2), decided_at=now - timedelta(days=1, hours=12))
        db.add_all([c1, c3, c4, c7, c8, c9, c11])
        db.commit()

        # 线索留言
        db.add_all(
            [
                Clue(item_id=i1.id, author_id=sunhao.id, content="我昨天下午也在 201 上过课，可以帮你问问值班老师。", created_at=now - timedelta(hours=18)),
                Clue(item_id=i1.id, author_id=zhouyi.id, content="卡是我舍友的，她学号末四位就是 3721，麻烦尽快处理认领。", created_at=now - timedelta(hours=9)),
                Clue(item_id=i3.id, author_id=chenlu.id, content="东门看台第二排缝隙里还卡着一只白色耳机盒，已联系发布者。", created_at=now - timedelta(hours=14)),
                Clue(item_id=i5.id, author_id=chenlu.id, content="综合楼 305 昨天下午有另一节课，建议问问那边的助教。", created_at=now - timedelta(days=3)),
            ]
        )
        db.commit()

        print(f"用户 {len([admin, chenlu, sunhao, zhouyi])} 个，分类 {len(cats)} 个，启事 11 条，认领申请 7 条，线索 4 条")
        print("管理员：admin / admin123（李其蔓）；普通用户：chenlu / member123（陈露）、sunhao / member123（孙浩）、zhouyi / member123（周怡）")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    seed(reset=args.reset)
