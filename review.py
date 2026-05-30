#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime
from collections import defaultdict

DATA_FILE = os.path.expanduser('~/.reviews.json')
VALID_CATEGORIES = ['耳机', '手机', '相机', '笔记本', '平板', '其他']


def validate_category(category):
    if category not in VALID_CATEGORIES:
        print(f'错误：分类必须是以下之一：{", ".join(VALID_CATEGORIES)}', file=sys.stderr)
        sys.exit(1)


def validate_score(score):
    if not (0.0 <= score <= 10.0):
        print('错误：评分必须在 0.0 到 10.0 之间', file=sys.stderr)
        sys.exit(1)


def load_data():
    if not os.path.exists(DATA_FILE):
        return {'products': []}
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        print('错误：数据文件损坏或无法读取', file=sys.stderr)
        sys.exit(1)


def save_data(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except IOError:
        print('错误：无法写入数据文件', file=sys.stderr)
        sys.exit(1)


def get_next_id(data):
    if not data['products']:
        return '1'
    max_id = max(int(p['id']) for p in data['products'])
    return str(max_id + 1)


def find_product(data, product_id):
    for p in data['products']:
        if p['id'] == product_id:
            return p
    return None


def cmd_add(args):
    validate_category(args.category)
    data = load_data()
    product = {
        'id': get_next_id(data),
        'name': args.name,
        'category': args.category,
        'brand': args.brand,
        'price': args.price,
        'created_at': datetime.now().isoformat(),
        'scores': {}
    }
    data['products'].append(product)
    save_data(data)
    print(f"已添加产品：{product['name']} (ID: {product['id']})")


def cmd_score(args):
    validate_score(args.score)
    data = load_data()
    product = find_product(data, args.id)
    if not product:
        print(f'错误：未找到ID为 {args.id} 的产品', file=sys.stderr)
        sys.exit(1)

    if args.dimension in product['scores']:
        print(f'错误：该维度已有评分，如需修改请使用update命令', file=sys.stderr)
        sys.exit(1)

    product['scores'][args.dimension] = {
        'score': args.score,
        'notes': args.notes or '',
        'date': datetime.now().isoformat()
    }
    save_data(data)
    print(f"已为「{product['name']}」添加「{args.dimension}」评分：{args.score}")


def cmd_update(args):
    validate_score(args.score)
    data = load_data()
    product = find_product(data, args.id)
    if not product:
        print(f'错误：未找到ID为 {args.id} 的产品', file=sys.stderr)
        sys.exit(1)

    if args.dimension not in product['scores']:
        print(f'错误：产品「{product["name"]}」没有「{args.dimension}」维度的评分，请使用score命令添加', file=sys.stderr)
        sys.exit(1)

    product['scores'][args.dimension]['score'] = args.score
    if args.notes is not None:
        product['scores'][args.dimension]['notes'] = args.notes
    product['scores'][args.dimension]['date'] = datetime.now().isoformat()
    save_data(data)
    print(f"已更新「{product['name']}」的「{args.dimension}」评分为：{args.score}")


def cmd_compare(args):
    data = load_data()
    p1 = find_product(data, args.id1)
    p2 = find_product(data, args.id2)

    if not p1 or not p2:
        missing = [args.id1] if not p1 else []
        if not p2:
            missing.append(args.id2)
        print(f'错误：未找到ID为 {", ".join(missing)} 的产品', file=sys.stderr)
        sys.exit(1)

    all_dims = sorted(set(list(p1['scores'].keys()) + list(p2['scores'].keys())))

    name1 = p1['name']
    name2 = p2['name']
    col1_w = max(10, len(name1))
    col2_w = max(10, len(name2))
    dim_w = max(10, max((len(d) for d in all_dims), default=10))

    print(f"{'维度':<{dim_w}} | {name1:<{col1_w}} | {name2:<{col2_w}}")
    print('-' * (dim_w + col1_w + col2_w + 6))

    for dim in all_dims:
        s1 = p1['scores'].get(dim)
        s2 = p2['scores'].get(dim)
        v1 = f"{s1['score']:.1f}" if s1 else '-'
        v2 = f"{s2['score']:.1f}" if s2 else '-'
        print(f"{dim:<{dim_w}} | {v1:<{col1_w}} | {v2:<{col2_w}}")

    if all_dims:
        avg1 = sum(s['score'] for s in p1['scores'].values()) / len(p1['scores']) if p1['scores'] else 0
        avg2 = sum(s['score'] for s in p2['scores'].values()) / len(p2['scores']) if p2['scores'] else 0
        print('-' * (dim_w + col1_w + col2_w + 6))
        print(f"{'平均分':<{dim_w}} | {avg1:<{col1_w}.1f} | {avg2:<{col2_w}.1f}")


def cmd_top(args):
    validate_category(args.category)
    data = load_data()
    candidates = []
    for p in data['products']:
        if p['category'] == args.category and args.dimension in p['scores']:
            candidates.append((p, p['scores'][args.dimension]['score']))

    if not candidates:
        print(f'在「{args.category}」分类中，没有产品有「{args.dimension}」维度的评分')
        return

    candidates.sort(key=lambda x: x[1], reverse=True)
    top5 = candidates[:5]

    print(f"「{args.category}」分类「{args.dimension}」维度 Top 5：")
    print('-' * 60)
    rank_w = 4
    name_w = max(20, max((len(p['name']) for p, _ in top5), default=20))
    brand_w = max(10, max((len(p['brand']) for p, _ in top5), default=10))

    print(f"{'排名':<{rank_w}} | {'产品名':<{name_w}} | {'品牌':<{brand_w}} | {'价格':<8} | 评分")
    print('-' * (rank_w + name_w + brand_w + 8 + 16))

    for i, (p, score) in enumerate(top5, 1):
        print(f"{i:<{rank_w}} | {p['name']:<{name_w}} | {p['brand']:<{brand_w}} | ¥{p['price']:<7} | {score:.1f}")


def cmd_export(args):
    data = load_data()
    product = find_product(data, args.id)
    if not product:
        print(f'错误：未找到ID为 {args.id} 的产品', file=sys.stderr)
        sys.exit(1)

    lines = []
    lines.append(f"# {product['name']} 评测报告")
    lines.append('')
    lines.append('## 基本信息')
    lines.append('')
    lines.append('| 项目 | 内容 |')
    lines.append('|------|------|')
    lines.append(f"| 品牌 | {product['brand']} |")
    lines.append(f"| 分类 | {product['category']} |")
    lines.append(f"| 价格 | ¥{product['price']} |")
    lines.append(f"| 评测日期 | {product['created_at'][:10]} |")
    lines.append('')

    if product['scores']:
        lines.append('## 维度评分')
        lines.append('')
        lines.append('| 维度 | 评分 | 备注 |')
        lines.append('|------|------|------|')
        for dim, s in sorted(product['scores'].items(), key=lambda x: -x[1]['score']):
            lines.append(f"| {dim} | {s['score']:.1f} | {s['notes']} |")
        lines.append('')

        avg = sum(s['score'] for s in product['scores'].values()) / len(product['scores'])
        lines.append(f'**综合平均分：{avg:.1f}**')
        lines.append('')

    content = '\n'.join(lines)
    filename = f"{product['name'].replace('/', '_')}_评测.md"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"已导出到 {filename}")


def main():
    parser = argparse.ArgumentParser(description='电子产品评测管理工具')
    subparsers = parser.add_subparsers(dest='command', required=True)

    p_add = subparsers.add_parser('add', help='添加新产品')
    p_add.add_argument('name', help='产品名称')
    p_add.add_argument('--category', required=True, help='产品分类')
    p_add.add_argument('--brand', required=True, help='品牌')
    p_add.add_argument('--price', required=True, type=int, help='价格')

    p_score = subparsers.add_parser('score', help='添加评分')
    p_score.add_argument('id', help='产品ID')
    p_score.add_argument('--dimension', required=True, help='评分维度')
    p_score.add_argument('--score', required=True, type=float, help='评分值')
    p_score.add_argument('--notes', help='备注')

    p_update = subparsers.add_parser('update', help='更新评分')
    p_update.add_argument('id', help='产品ID')
    p_update.add_argument('--dimension', required=True, help='评分维度')
    p_update.add_argument('--score', required=True, type=float, help='新评分值')
    p_update.add_argument('--notes', help='新备注（可选）')

    p_compare = subparsers.add_parser('compare', help='对比两款产品')
    p_compare.add_argument('id1', help='产品1 ID')
    p_compare.add_argument('id2', help='产品2 ID')

    p_top = subparsers.add_parser('top', help='查看Top5排名')
    p_top.add_argument('--category', required=True, help='产品分类')
    p_top.add_argument('--dimension', required=True, help='评分维度')

    p_export = subparsers.add_parser('export', help='导出评测报告')
    p_export.add_argument('id', help='产品ID')

    args = parser.parse_args()

    if args.command == 'add':
        cmd_add(args)
    elif args.command == 'score':
        cmd_score(args)
    elif args.command == 'update':
        cmd_update(args)
    elif args.command == 'compare':
        cmd_compare(args)
    elif args.command == 'top':
        cmd_top(args)
    elif args.command == 'export':
        cmd_export(args)


if __name__ == '__main__':
    main()
