import random
from datetime import datetime
import sys
from pathlib import Path


# 颜色ANSI转义序列
class Color:
    BLUE = "\033[94m"  # B级-蓝色
    PURPLE = "\033[95m"  # A级-紫色
    GOLD = "\033[93m"  # S级-金色
    LIGHT_GREEN = "\033[92m"  # 优良（<65抽/高概率）
    ORANGE = "\033[33m"  # 一般（65-75抽/中等概率）
    RED = "\033[91m"  # 较差（>75抽/低概率）/歪
    RESET = "\033[0m"  # 重置颜色


def get_inf():
    """读取抽卡状态信息，包括各级保底情况"""
    with open('inf.txt', 'r', encoding='utf-8') as f:
        to_next_A, to_next_S, is_big_S, is_big_A = map(int, f.read().split())
    return to_next_A, to_next_S, is_big_S, is_big_A


def write_inf(to_next_a, to_next_s, is_big_S, is_big_A):
    """写入抽卡状态信息"""
    with open('inf.txt', 'w', encoding='utf-8') as f:
        f.write(f'{to_next_a} {to_next_s} {is_big_S} {is_big_A}')


def reset():
    """重置抽卡状态"""
    with open('inf.txt', 'w', encoding='utf-8') as f:
        f.write(f"10 90 0 0")
    print("已重置抽卡状态")


def get_gacha_pool() -> tuple[str, str, list[str], str, list[str]]:
    """获取卡池信息"""
    with open('gacha_pool.txt', 'r', encoding='utf-8') as f:
        S = f.readline().strip()  # S级UP角色（限定）
        S_c = f.readline().strip()  # S级常驻角色
        A = f.readline().strip().split()  # A级UP角色
        A_c = f.readline().strip()  # A级常驻角色
        B = f.readline().strip().split()  # B级物品
    return S, S_c, A, A_c, B


def show_pool():
    """显示卡池内容"""
    S, S_c, A, A_c, B = get_gacha_pool()
    print("\n===== 卡池信息 =====")
    print(f"{Color.GOLD}S级UP(限定): {S}{Color.RESET}")
    print(f"{Color.GOLD}S级常驻: {S_c}{Color.RESET}")
    print(f"{Color.PURPLE}A级UP: {', '.join(A)}{Color.RESET}")
    print(f"{Color.PURPLE}A级常驻: {A_c}{Color.RESET}")
    print(f"{Color.BLUE}B级物品: {', '.join(B)}{Color.RESET}")
    print("===================\n")


def chose_one(to_next_a: int, to_next_s: int, is_big_S: int, is_big_A: int) -> str:
    """单次抽卡逻辑"""
    S, S_c, A, A_c, B = get_gacha_pool()
    es = 0.006  # S级基础概率
    ea = 0.072  # A级基础概率

    # S级概率随保底递增
    if to_next_s <= 17:
        es = min(0.006 + 0.06 * (17 - to_next_s), 1)

    # A级保底触发
    if to_next_a <= 1:
        if is_big_A:
            result = random.choice(A)
            write_inf(10, to_next_s - 1, is_big_S, 0)
        else:
            result = random.choice(A_c.split())
            write_inf(10, to_next_s - 1, is_big_S, 1)
        return result

    # S级保底触发
    if to_next_s <= 1:
        if is_big_S:
            write_inf(to_next_a - 1, 90, 0, is_big_A)
            return S
        else:
            b = random.random()
            if b < 0.5:
                write_inf(to_next_a - 1, 90, 0, is_big_A)
                return S
            else:
                write_inf(to_next_a - 1, 90, 1, is_big_A)
                return random.choice(S_c.split())

    # 常规抽卡逻辑
    rand = random.random()
    if rand <= es:
        if is_big_S:
            write_inf(to_next_a - 1, 90, 0, is_big_A)
            return S
        else:
            b = random.random()
            if b < 0.5:
                write_inf(to_next_a - 1, 90, 0, is_big_A)
                return S
            else:
                write_inf(to_next_a - 1, 90, 1, is_big_A)
                return random.choice(S_c.split())
    elif es < rand <= es + ea:
        if is_big_A:
            write_inf(10, to_next_s - 1, is_big_S, 0)
            return random.choice(A)
        else:
            b = random.random()
            if b < 0.75:
                result = random.choice(A)
                write_inf(10, to_next_s - 1, is_big_S, 0)
            else:
                result = random.choice(A_c.split())
                write_inf(10, to_next_s - 1, is_big_S, 1)
            return result
    else:
        write_inf(to_next_a - 1, to_next_s - 1, is_big_S, is_big_A)
        return random.choice(B)


def set_log(result, level):
    """记录抽卡历史，包含等级信息"""
    now = datetime.now()
    formatted_time = now.strftime("%Y年%m月%d日 %H时%M分%S秒")
    with open('history.log', 'a', encoding='utf-8') as f:
        f.write(f"{formatted_time}::{level}::{result}\n")


def clear_log():
    """清空抽卡记录"""
    with open('history.log', 'w', encoding='utf-8') as f:
        f.write("")


def stat_golden_draws():
    """统计所有S级物品，显示距离上一个金的间隔抽数及详细总结"""
    # 检查日志文件是否存在
    if not Path('history.log').exists() or Path('history.log').stat().st_size == 0:
        print("暂无抽卡记录，无法统计")
        return

    # 获取卡池信息（区分UP和常驻S级）
    S_up, S_perm, _, _, _ = get_gacha_pool()
    S_perm_list = S_perm.split()  # 常驻S级列表

    # 读取日志并筛选S级记录
    golden_records = []  # 存储(S级物品, 累计抽数)
    total_draws = 0  # 累计抽数

    with open('history.log', 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            # 解析日志行：时间::等级::物品
            parts = line.split("::")
            if len(parts) != 3:
                continue
            _, level, item = parts
            total_draws += 1  # 每一行都是一次抽卡
            if level == "S级":
                golden_records.append((item, total_draws))

    if not golden_records:
        print("暂无S级物品获取记录")
        return

    # 初始化统计变量
    total_s = len(golden_records)
    up_s = 0  # 限定（UP）S级数量
    perm_s = 0  # 常驻S级数量
    small_pity_count = 0  # 小保底总次数
    small_pity_success = 0  # 小保底不歪次数
    prev_is_big = 0  # 前一次是否为大保底（0=小保底，1=大保底）

    # 输出间隔统计
    print("\n===== S级物品间隔统计 =====")
    prev_total = 0  # 上一个金的累计抽数
    for item, curr_total in golden_records:
        # 计算间隔抽数
        interval = curr_total - prev_total
        prev_total = curr_total

        # 判断是否为UP或常驻
        if item == S_up:
            up_s += 1
        else:
            perm_s += 1

        # 判断是否为小保底及是否不歪
        if prev_is_big == 0:  # 当前是小保底
            small_pity_count += 1
            if item == S_up:
                small_pity_success += 1

        # 更新下一次保底状态
        if item == S_up:
            prev_is_big = 0  # 抽到UP，下次为小保底
        else:
            prev_is_big = 1  # 抽到常驻（歪），下次为大保底

        # 判断是否歪了
        is_wrong = f"{Color.RED}歪{Color.RESET}" if (item != S_up and item in S_perm_list) else ""

        # 间隔抽数颜色判断
        if interval < 65:
            interval_color = Color.LIGHT_GREEN
        elif 65 <= interval <= 75:
            interval_color = Color.ORANGE
        else:
            interval_color = Color.RED

        # 横线长度对应间隔抽数（最长100字符）
        line_length = min(interval, 100)
        hline = "-" * line_length

        # 输出单条记录
        print(f"{item}：{interval_color}{hline} {interval}抽{Color.RESET} {is_wrong}")

    # 计算小保底不歪率
    if small_pity_count == 0:
        small_pity_rate = 0.0
    else:
        small_pity_rate = small_pity_success / small_pity_count

    # 不歪率颜色
    if small_pity_rate > 0.6:
        rate_color = Color.LIGHT_GREEN
    elif 0.4 < small_pity_rate <= 0.6:
        rate_color = Color.ORANGE
    else:
        rate_color = Color.RED

    # 输出统计总结
    print("\n===== 统计总结 =====")
    print(f"总共获得S级: {total_s}个")
    print(f"其中限定(S级UP): {up_s}个")
    print(f"其中常驻(S级常驻): {perm_s}个")
    print(f"小保底总次数: {small_pity_count}次")
    print(f"小保底不歪率: {rate_color}{small_pity_rate:.2%}{Color.RESET}")
    print("====================\n")


def single_draw():
    """单抽功能"""
    to_next_a, to_next_s, is_big_S, is_big_A = get_inf()
    result = chose_one(to_next_a, to_next_s, is_big_S, is_big_A)

    # 获取卡池数据用于判断稀有度
    S, S_c, A, A_c, _ = get_gacha_pool()
    s_total = [S] + S_c.split()
    a_total = A + A_c.split()

    # 标记稀有度、颜色和等级
    if result in s_total:
        color = Color.GOLD
        rarity = "【S级】"
        level = "S级"
    elif result in a_total:
        color = Color.PURPLE
        rarity = "【A级】"
        level = "A级"
    else:
        color = Color.BLUE
        rarity = "【B级】"
        level = "B级"

    print(f"恭喜获得: {color}{rarity} {result}{Color.RESET}")
    set_log(result, level)
    return result


def ten_draws(show_details=True):
    """十连抽功能，show_details控制是否显示每抽详情"""
    if show_details:
        print("开始十连抽...")

    results = []
    S, S_c, A, A_c, _ = get_gacha_pool()
    s_total = [S] + S_c.split()
    a_total = A + A_c.split()

    for _ in range(10):
        to_next_a, to_next_s, is_big_S, is_big_A = get_inf()
        result = chose_one(to_next_a, to_next_s, is_big_S, is_big_A)
        results.append(result)

        # 确定当前抽卡的等级
        if result in s_total:
            level = "S级"
        elif result in a_total:
            level = "A级"
        else:
            level = "B级"
        set_log(result, level)

    # 准备输出内容
    if show_details:
        formatted_results = []
        for i, res in enumerate(results, 1):
            if res in s_total:
                color = Color.GOLD
                rarity = "【S级】"
            elif res in a_total:
                color = Color.PURPLE
                rarity = "【A级】"
            else:
                color = Color.BLUE
                rarity = "【B级】"

            # 格式化单条内容，确保统一宽度
            text = f"第{i}抽: {rarity} {res}"
            formatted = f"{color}{text:{30}}{Color.RESET}"
            formatted_results.append(formatted)

        # 分两行显示，每行5个
        print(''.join(formatted_results[:5]))
        print(''.join(formatted_results[5:]))

    # 统计结果
    s_count = sum(1 for r in results if r in s_total)
    a_count = sum(1 for r in results if r in a_total)
    b_count = 10 - s_count - a_count

    if show_details:
        # 总结部分带颜色
        print(f"\n十连总结: "
              f"{Color.GOLD}S级 {s_count}个{Color.RESET}, "
              f"{Color.PURPLE}A级 {a_count}个{Color.RESET}, "
              f"{Color.BLUE}B级 {b_count}个{Color.RESET}")

    return results, s_count, a_count, b_count


def auto_ten_draws(n):
    """自动进行n次十连抽"""
    if n <= 0:
        print("请输入有效的十连次数（正整数）")
        return

    print(f"开始自动进行{Color.LIGHT_GREEN}{n}{Color.RESET}次十连抽...")

    # 总体统计
    total_s = 0
    total_a = 0
    total_b = 0
    total_draws = n * 10
    s_items = []  # 记录获得的所有S级物品

    S, S_c, _, _, _ = get_gacha_pool()
    s_total = [S] + S_c.split()

    for i in range(n):
        print(f"\n----- 第{i + 1}次十连 -----")
        results, s_count, a_count, b_count = ten_draws(show_details=True)

        # 更新统计
        total_s += s_count
        total_a += a_count
        total_b += b_count

        # 记录获得的S级物品
        for item in results:
            if item in s_total:
                s_items.append(item)

    # 显示总体统计
    print(f"\n===== 自动抽卡完成 =====")
    print(f"共进行了 {n} 次十连抽，总计 {total_draws} 抽")
    print(f"总体收获: "
          f"{Color.GOLD}S级 {total_s}个{Color.RESET}, "
          f"{Color.PURPLE}A级 {total_a}个{Color.RESET}, "
          f"{Color.BLUE}B级 {total_b}个{Color.RESET}")

    if s_items:
        print(f"获得的S级物品: {Color.GOLD}{', '.join(s_items)}{Color.RESET}")
    else:
        print(f"{Color.RED}本次自动抽卡未获得任何S级物品{Color.RESET}")
    print("=======================\n")


def show_status():
    """显示当前抽卡状态"""
    to_next_a, to_next_s, is_big_S, is_big_A = get_inf()
    print(f"\n当前状态:")
    print(f"距离下次A级保底: {to_next_a}次")
    print(f"距离下次S级保底: {to_next_s}次")
    print(f"是否触发S级大保底: {'是' if is_big_S else '否'}")
    print(f"是否触发A级大保底: {'是' if is_big_A else '否'}\n")


def check_and_create_files():
    """检查并创建必要的文件"""
    # 检查并创建inf.txt（抽卡状态文件）
    if not Path('inf.txt').exists():
        with open('inf.txt', 'w', encoding='utf-8') as f:
            f.write("10 90 0 0")  # 初始状态
        print("已创建初始抽卡状态文件(inf.txt)")

    # 检查并创建gacha_pool.txt（卡池配置文件）
    if not Path('gacha_pool.txt').exists():
        with open('gacha_pool.txt', 'w', encoding='utf-8') as f:
            f.write("爱丽丝\n")  # S级UP(限定)
            f.write("莱卡恩 丽娜 11号 珂蕾妲 猫宫又奈 格莉丝\n")  # S级常驻
            f.write("苍角 赛斯\n")  # A级UP
            f.write(
                "潘引壶 妮可 派派 波可娜 露西 安东 本 可琳 比利 双生泣星 星徽引擎 贵重骨核 裁纸刀 时光切片 兔能环 比格气缸 人为刀俎\n")  # A级常驻
            f.write(
                "残响-I型 残响-II型 残响-III型 湍流-矢型 湍流-铳型 湍流-斧型 电磁暴-壹式 电磁暴-贰式 电磁暴-叁式 月相-上弦 灰烬-钴蓝\n")  # B级物品
        print("已创建默认卡池配置文件(gacha_pool.txt)")

    # 检查并创建history.log（抽卡日志文件）
    if not Path('history.log').exists():
        with open('history.log', 'w', encoding='utf-8') as f:
            f.write("")  # 空文件
        print("已创建抽卡日志文件(history.log)")


def main():
    # 启动时检查并创建必要文件
    check_and_create_files()

    print("===========欢迎使用绝区零抽卡模拟器==========")
    print("支持的操作命令:")
    print("single/单抽 - 进行一次抽卡")
    print("ten/十连 - 进行十次抽卡")
    print("auto n/自动 n - 自动进行n次十连抽（n为正整数）")
    print("pool/卡池 - 查看当前卡池内容")
    print("status/状态 - 查看当前抽卡状态（保底进度）")
    print("reset/重置 - 重置抽卡状态（保底进度）")
    print("clearlog/清空日志 - 清除所有抽卡历史记录")
    print("stats/统计 - 查看S级物品获取记录及间隔统计")
    print("exit/退出 - 退出模拟器")
    print("输入help可查看操作说明")
    print("========================================")

    while True:
        choice = input("请输入操作命令: ").strip()

        # 使用match case替代原来的if-elif-else结构
        match choice.split():
            case ['single'] | ['单抽']:
                single_draw()
            case ['ten'] | ['十连']:
                ten_draws()
            case ['auto', n] | ['自动', n]:
                try:
                    count = int(n)
                    auto_ten_draws(count)
                except ValueError:
                    print("无效的次数，请输入正整数")
            case ['pool'] | ['卡池']:
                show_pool()
            case ['status'] | ['状态']:
                show_status()
            case ['reset'] | ['重置']:
                reset()
            case ['clear-log'] | ['清空日志']:
                clear_log()
                print("已清空抽卡记录")
            case ['stats'] | ['统计']:
                stat_golden_draws()
            case ['exit'] | ['退出']:
                print("感谢使用，再见！")
                sys.exit(0)
            case ['help']:
                print("\n操作说明:")
                print("single/单抽 - 进行一次抽卡")
                print("ten/十连 - 进行十次抽卡")
                print("auto n/自动 n - 自动进行n次十连抽（n为正整数）")
                print("pool/卡池 - 显示当前卡池中各等级物品")
                print("status/状态 - 显示保底进度和大保底状态")
                print("reset/重置 - 重置保底进度和大保底状态")
                print("clear-log/清空日志 - 清除所有抽卡历史日志")
                print("stats/统计 - 显示S级物品间隔抽数及统计总结")
                print("exit/退出 - 退出模拟器\n")
            case _:  # 匹配所有其他情况
                print("无效的操作命令，请重新输入（输入help可查看支持的命令）")

        print("----------------------")


if __name__ == '__main__':
    main()
