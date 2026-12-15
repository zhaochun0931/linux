import os
import random
import readline  # 支持在 macOS/Linux 终端使用上下方向键回溯历史输入
import torch
from mini_calc_gpt import MiniCalcGPT, device

# 1. 初始化模型骨架并安全加载保存好的权重
MODEL_PATH = "calc_gpt.pth"
if not os.path.exists(MODEL_PATH):
    print(f"找不到模型文件 '{MODEL_PATH}'，请先运行 mini_calc_gpt.py 完成训练。")
    exit(1)

model = MiniCalcGPT().to(device)
model.load_state_dict(torch.load(MODEL_PATH, map_location=device, weights_only=True))
model.eval()

# 严格限制合法的输入题目字符（排除词表里的 '='、'r' 等特殊符号，防止格式污染）
ALLOWED_INPUT_CHARS = set("0123456789+-*/")


def run_benchmark(total: int = 1000, show_errors: int = 8):
    """随机生成指定数量的 2 位数四则运算题，统计准确率并展示典型错题"""
    correct = 0
    errors = []  # 用于记录错题

    for _ in range(total):
        op = random.choice(['+', '-', '*', '/'])
        a, b = random.randint(1, 99), random.randint(1, 99)

        if op == '+':
            truth = str(a + b)
        elif op == '-':
            truth = str(a - b)
        elif op == '*':
            truth = str(a * b)
        else:
            q, r = divmod(a, b)
            truth = f"{q}r{r}" if r != 0 else str(q)

        expr_str = f"{a}{op}{b}"
        pred = model.calculate(expr_str)

        if pred == truth:
            correct += 1
        else:
            # 保存错题三元组：(算式, AI预测值, 标准答案)
            errors.append((expr_str, pred, truth))

    print(f"📊 {total} 题随机摸底准确率: {correct / total * 100:.2f}% ({correct}/{total})")

    # 如果有错题，打印前几道错题进行诊断
    if errors:
        print(f"❌ 错题抽样（共 {len(errors)} 题，展示前 {min(show_errors, len(errors))} 题）:")
        for expr_str, pred, truth in errors[:show_errors]:
            print(f"   • {expr_str:<7} | AI 算成: {pred:<6} (正确答案: {truth})")
    print()


print("==========================================")
print("迷你算术 AI 已就绪！支持 2 位数以内的 + - * /")
print("• 直接输入算式按回车计算（如 89 * 66）")
print("• 输入 t 运行 1000 题自动准确率测试（含错题分析）")
print("• 输入 q 退出程序")
print("==========================================\n")

# 2. 开启交互式循环
while True:
    expr = input("请输入算式 > ").strip()

    # 退出指令
    if expr.lower() in ["q", "quit", "exit"]:
        print("已退出。")
        break

    # 触发批量准确率测试
    if expr.lower() in ["t", "test"]:
        print("正在生成 1000 道测试题并评估中...")
        run_benchmark(1000)
        continue

    if not expr:
        continue

    # 预处理：去掉空格和末尾顺手敲的等号
    clean_expr = expr.replace(" ", "").rstrip("=")

    # 严格校验字符（拦截中间带 '=' 或 'r' 的异常输入）
    invalid_chars = [c for c in clean_expr if c not in ALLOWED_INPUT_CHARS]
    if invalid_chars:
        print(f"不支持的字符: {invalid_chars}（仅支持数字和 + - * /）\n")
        continue

    # 长度保护（防止输入超长算式超出模型的 BLOCK_SIZE=24 上限报错）
    if len(clean_expr) > 10:
        print("算式过长，请输入 2 位数以内的四则运算。\n")
        continue

    # 推理并打印结果
    pred = model.calculate(clean_expr)
    print(f"AI 计算结果: {pred}\n")
