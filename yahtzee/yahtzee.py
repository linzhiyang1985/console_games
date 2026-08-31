import random
import os
import sys
import time
import re


# ========== 颜色定义 ==========
class Colors:
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    GRAY = '\033[90m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    BG_BLACK = '\033[40m'
    BG_WHITE = '\033[47m'
    BG_GRAY = '\033[100m'
    RESET = '\033[0m'

import threading
from playsound3 import playsound

class LoopPlayer(threading.Thread):
    def __init__(self):
        super().__init__()
        self.sound_file_path = 'sound/white_noise.mp3'
        self.track_length = 262
        self.sound_handle = None
        self.is_stop = False
        
    def run(self):
        start_time = time.time()
        self.sound_handle = playsound(self.sound_file_path, block=False)
        while not self.is_stop:
            if time.time() - start_time >= self.track_length: # whole sound duration
                # play random sound
                self.sound_handle.stop()
                self.sound_handle = playsound(self.sound_file_path, block=False)
                start_time = time.time()
            time.sleep(1)
        self.sound_handle.stop()
    
    def stop(self):
        self.is_stop = True

def render(text, color):
    """带颜色的文本"""
    return f"{color}{text}{Colors.RESET}"

WIDECHAR_PATTERN = re.compile(r'[\u3000-\uffff]{1}')  # 任意宽字符, 如Emoji

# ========== 骰子ASCII艺术 ==========
DICE_ART = {
    1: [
        "┌───────┐",
        "│       │",
        "│   ●   │",
        "│       │",
        "└───────┘",
    ],
    2: [
        "┌───────┐",
        "│ ●     │",
        "│       │",
        "│     ● │",
        "└───────┘",
    ],
    3: [
        "┌───────┐",
        "│ ●     │",
        "│   ●   │",
        "│     ● │",
        "└───────┘",
    ],
    4: [
        "┌───────┐",
        "│ ●   ● │",
        "│       │",
        "│ ●   ● │",
        "└───────┘",
    ],
    5: [
        "┌───────┐",
        "│ ●   ● │",
        "│   ●   │",
        "│ ●   ● │",
        "└───────┘",
    ],
    6: [
        "┌───────┐",
        "│ ●   ● │",
        "│ ●   ● │",
        "│ ●   ● │",
        "└───────┘",
    ],
}

DICE_ART_HIGHLIGHT = {
    1: [
        "╔═══════╗",
        "║       ║",
        "║   ◉   ║",
        "║       ║",
        "╚═══════╝",
    ],
    2: [
        "╔═══════╗",
        "║ ◉     ║",
        "║       ║",
        "║     ◉ ║",
        "╚═══════╝",
    ],
    3: [
        "╔═══════╗",
        "║ ◉     ║",
        "║   ◉   ║",
        "║     ◉ ║",
        "╚═══════╝",
    ],
    4: [
        "╔═══════╗",
        "║ ◉   ◉ ║",
        "║       ║",
        "║ ◉   ◉ ║",
        "╚═══════╝",
    ],
    5: [
        "╔═══════╗",
        "║ ◉   ◉ ║",
        "║   ◉   ║",
        "║ ◉   ◉ ║",
        "╚═══════╝",
    ],
    6: [
        "╔═══════╗",
        "║ ◉   ◉ ║",
        "║ ◉   ◉ ║",
        "║ ◉   ◉ ║",
        "╚═══════╝",
    ],
}

# ========== 得分类别定义 ==========
CATEGORIES = [
    # 上半区
    ("ones", "Ones", "一点", "upper"),
    ("twos", "Twos", "二点", "upper"),
    ("threes", "Threes", "三点", "upper"),
    ("fours", "Fours", "四点", "upper"),
    ("fives", "Fives", "五点", "upper"),
    ("sixes", "Sixes", "六点", "upper"),
    # 下半区
    ("three_of_kind", "3 of a Kind", "三条", "lower"),
    ("four_of_kind", "4 of a Kind", "四条", "lower"),
    ("full_house", "Full House", "葫芦", "lower"),
    ("sm_straight", "Sm. Straight", "小顺子", "lower"),
    ("lg_straight", "Lg. Straight", "大顺子", "lower"),
    ("yahtzee", "Yahtzee", "快艇", "lower"),
    ("chance", "Chance", "机会", "lower"),
]

CATEGORY_KEYS = [cat[0] for cat in CATEGORIES]
CATEGORY_EN_NAMES = [cat[1] for cat in CATEGORIES]
CATEGORY_CH_NAMES = [cat[2] for cat in CATEGORIES]

# ========== 得分计算函数 ==========
def calc_upper(dice, number):
    """计算上半区得分：所有指定点数的总和"""
    return sum(d for d in dice if d == number)

def calc_three_of_kind(dice):
    """三条：至少3颗相同，总和"""
    for n in range(1, 7):
        if dice.count(n) >= 3:
            return sum(dice)
    return 0

def calc_four_of_kind(dice):
    """四条：至少4颗相同，总和"""
    for n in range(1, 7):
        if dice.count(n) >= 4:
            return sum(dice)
    return 0

def calc_full_house(dice):
    """葫芦：3颗+2颗，固定25分"""
    counts = sorted([dice.count(n) for n in set(dice)], reverse=True)
    if counts == [3, 2] or counts == [5]:
        return 25
    return 0

def calc_sm_straight(dice):
    """小顺子：4颗连续，固定30分"""
    unique = sorted(set(dice))
    straights = [{1, 2, 3, 4}, {2, 3, 4, 5}, {3, 4, 5, 6}]
    for s in straights:
        if s.issubset(set(unique)):
            return 30
    return 0

def calc_lg_straight(dice):
    """大顺子：5颗连续，固定40分"""
    unique = sorted(set(dice))
    if unique == [1, 2, 3, 4, 5] or unique == [2, 3, 4, 5, 6]:
        return 40
    return 0

def calc_yahtzee(dice):
    """快艇：5颗全同，固定50分"""
    if len(set(dice)) == 1:
        return 50
    return 0

def calc_chance(dice):
    """机会：总和"""
    return sum(dice)

def calculate_score(category_key, dice):
    """计算指定类别的得分"""
    if category_key == "ones":
        return calc_upper(dice, 1)
    elif category_key == "twos":
        return calc_upper(dice, 2)
    elif category_key == "threes":
        return calc_upper(dice, 3)
    elif category_key == "fours":
        return calc_upper(dice, 4)
    elif category_key == "fives":
        return calc_upper(dice, 5)
    elif category_key == "sixes":
        return calc_upper(dice, 6)
    elif category_key == "three_of_kind":
        return calc_three_of_kind(dice)
    elif category_key == "four_of_kind":
        return calc_four_of_kind(dice)
    elif category_key == "full_house":
        return calc_full_house(dice)
    elif category_key == "sm_straight":
        return calc_sm_straight(dice)
    elif category_key == "lg_straight":
        return calc_lg_straight(dice)
    elif category_key == "yahtzee":
        return calc_yahtzee(dice)
    elif category_key == "chance":
        return calc_chance(dice)
    return 0

# ========== 玩家类 ==========
class Player:
    def __init__(self, name, is_ai=False):
        self.name = name
        self.is_ai = is_ai
        self.scores = {key: None for key in CATEGORY_KEYS}
        self.dice = [0, 0, 0, 0, 0]
        self.kept = [False, False, False, False, False]
        self.roll_count = 0
        self.yahtzee_bonus = 0

    def roll_dice(self):
        """投掷未保留的骰子"""
        for i in range(5):
            if not self.kept[i]:
                self.dice[i] = random.randint(1, 6)
        self.roll_count += 1

    def reset_turn(self):
        """重置回合状态"""
        self.dice = [0, 0, 0, 0, 0]
        self.kept = [False, False, False, False, False]
        self.roll_count = 0

    def get_upper_total(self):
        """上半区总分（不含奖励）"""
        upper_keys = CATEGORY_KEYS[:6]
        return sum(self.scores[k] for k in upper_keys if self.scores[k] is not None)

    def get_upper_bonus(self):
        """上半区奖励分：>=63得35分"""
        if self.get_upper_total() >= 63:
            return 35
        return 0

    def get_lower_total(self):
        """下半区总分"""
        lower_keys = CATEGORY_KEYS[6:]
        total = sum(self.scores[k] for k in lower_keys if self.scores[k] is not None)
        return total + self.yahtzee_bonus

    def get_total(self):
        """总分"""
        return self.get_upper_total() + self.get_upper_bonus() + self.get_lower_total()

    def is_complete(self):
        """是否所有类别都已填写"""
        return all(v is not None for v in self.scores.values())

    def available_categories(self):
        """返回可用的类别列表"""
        return [k for k in CATEGORY_KEYS if self.scores[k] is None]

# ========== UI渲染函数 ==========
def clear_screen():
    """清屏"""
    os.system('cls' if os.name == 'nt' else 'clear')

def format_line(text, width, fixed_head_pad=-1):
    """格式化文本为指定宽度"""
    display_text = re.sub(r'\x1b\[\d+m', '', text)
    display_text_len = len(display_text)
    padding_width = width - display_text_len - len(WIDECHAR_PATTERN.findall(text))
    half_padding = padding_width // 2
    if fixed_head_pad == -1:
        fixed_head_pad = half_padding
    return f"{' ' * fixed_head_pad}{text}{' ' * (padding_width - fixed_head_pad)}"

def print_header():
    """打印游戏标题头"""
    width = 80
    text = f'╔{"═" * (width - 2)}╗'
    print(render(text, Colors.BLUE + Colors.BOLD))

    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("▓"*24, 28, fixed_head_pad=2), Colors.WHITE) +\
            render(format_line("【Yahtzee 快艇骰子】", width-58), Colors.YELLOW + Colors.BOLD) +\
            render(format_line("▓"*24, 28), Colors.WHITE) +\
        render("║", Colors.BLUE + Colors.BOLD))

    print(render("╠" + "═" * (width - 2) + "╣", Colors.BLUE + Colors.BOLD))

def print_turn_info(player, turn_num):
    """打印回合信息"""
    width = 80
    turn_str = f"第 {turn_num} 回合 / 共 13 回合  --  {player.name} 的回合"
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line(turn_str, width-2), Colors.CYAN + Colors.BOLD) +\
        render("║", Colors.BLUE + Colors.BOLD))
    print(render("╠" + "═" * (width - 2) + "╣", Colors.BLUE + Colors.BOLD))

def print_dice_row(dice, kept):
    width = 80

    """打印骰子行"""
    rows = 5
    for line in range(rows):
        line_arr = []
        for i in range(5):
            d = dice[i]
            if kept[i]:
                art = DICE_ART_HIGHLIGHT
                color = Colors.GREEN + Colors.BOLD
            else:
                art = DICE_ART
                color = Colors.WHITE
            if d == 0:
                empty = [
                    "┌───────┐",
                    "│       │",
                    "│   ?   │",
                    "│       │",
                    "└───────┘",
                ]
                line_arr.append(render(empty[line], Colors.YELLOW))
            else:
                line_arr.append(render(art[d][line], color))
        print(render("║" + ' '*8, Colors.BLUE + Colors.BOLD) +\
          format_line('    '.join(line_arr), width - 18) +\
          render(' '*8 + "║", Colors.BLUE + Colors.BOLD))
    print(render("║" + " " * (width - 2) + "║", Colors.BLUE + Colors.BOLD))

    num_arr = []
    for i in range(5):
        status = render("[保留]", Colors.GREEN) if kept[i] else render("[投掷]", Colors.CYAN)
        num_arr.append(render(f"骰{i+1}", Colors.WHITE + Colors.BOLD) + status)
    print(render("║" + ' '*8, Colors.BLUE + Colors.BOLD) +\
          format_line('    '.join(num_arr), width - 18) +\
          render(' '*8 + "║", Colors.BLUE + Colors.BOLD))
    print(render("║" + " " * (width - 2) + "║", Colors.BLUE + Colors.BOLD))

def print_roll_info(roll_count, can_roll):
    """打印投掷次数和ROLL按钮"""
    width = 80
    line = ''
    roll_str = f"投掷次数: {roll_count}/3"
    line += render(format_line(roll_str, (width-2)//2, fixed_head_pad=8), Colors.WHITE + Colors.BOLD)

    if can_roll:
        btn = render("[  ROLL 掷骰  ]", Colors.GREEN + Colors.BOLD + Colors.UNDERLINE)
    else:
        btn = render("[  ROLL 掷骰  ]", Colors.WHITE)
    line += format_line(btn, (width-2)//2, fixed_head_pad=14)

    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line(line, width-2), Colors.CYAN + Colors.BOLD) +\
        render("║", Colors.BLUE + Colors.BOLD))

    print(render("╚" + "═" * (width - 2) + "╝", Colors.BLUE + Colors.BOLD))
    print()

def print_scorecard(players, current_player_idx=None):
    """打印得分卡表格"""
    col_width_cat = 28
    col_width_score = 12
    total_width = col_width_cat + len(players) * col_width_score + 4

    def print_separator_type1():
        nonlocal col_width_cat, col_width_score
        print(render("╠" +\
                    "═" * col_width_cat +\
                    "╤" +\
                    "╤".join(["═" * col_width_score for _ in range(len(players))]) +\
                    "╣"
            , Colors.BLUE + Colors.BOLD))
    
    def print_separator_type2():
        nonlocal col_width_cat, col_width_score
        print(render("╠" +\
                    "═" * col_width_cat +\
                    "╧" +\
                    "╧".join(["═" * col_width_score for _ in range(len(players))]) +\
                    "╣"
            , Colors.BLUE + Colors.BOLD))
    
    def print_separator_type3():
        nonlocal col_width_cat, col_width_score
        print(render("╠" +\
                    "─" * col_width_cat +\
                    "┼" +\
                    "┼".join(["─" * col_width_score for _ in range(len(players))]) +\
                    "╣"
            , Colors.BLUE + Colors.BOLD))
    
    def print_separator_type4():
        nonlocal col_width_cat, col_width_score
        print(render("╠" +\
                    "═" * col_width_cat +\
                    "╪" +\
                    "╪".join(["═" * col_width_score for _ in range(len(players))]) +\
                    "╣"
            , Colors.BLUE + Colors.BOLD))

    print(render("╔" + "═" * (total_width - 2) + "╗", Colors.BLUE + Colors.BOLD))

    title = "SCORE CARD (得分卡)"
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line(title, total_width-2), Colors.YELLOW + Colors.BOLD) +\
          render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type1()

    rendered_player_headers = []
    for p in players:
        name = p.name[:col_width_score - 2]
        if current_player_idx is not None and p == players[current_player_idx]:
            rendered_player_headers.append(
                render(format_line(name, col_width_score, fixed_head_pad=1), Colors.MAGENTA + Colors.BOLD + Colors.UNDERLINE))
        else:
            rendered_player_headers.append(
                render(format_line(name, col_width_score, fixed_head_pad=1), Colors.WHITE + Colors.BOLD))
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("Category", col_width_cat, fixed_head_pad=1), Colors.BOLD + Colors.WHITE), end='')
    for r in rendered_player_headers:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type2()

    print_section(players, "上半区 (Upper Section)", 0, 6, col_width_cat, col_width_score, current_player_idx)

    print_separator_type3()
        
    rendered_player_bonus = []
    for p in players:
        bonus = p.get_upper_bonus()
        upper = p.get_upper_total()
        upper_total_str = f"{upper}/63"

        color = Colors.GREEN + Colors.BOLD if bonus > 0 else Colors.WHITE
        
        rendered_player_bonus.append(
            render(format_line(upper_total_str, col_width_score, fixed_head_pad=1), color)
        )
    
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("Bonus(上半区>=63 奖励35)", col_width_cat, fixed_head_pad=1), Colors.CYAN), end='')
    for r in rendered_player_bonus:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type4()
    
    rendered_player_upper_subtotal = []
    for p in players:
        val = p.get_upper_total() + p.get_upper_bonus()
        s = str(val)
        rendered_player_upper_subtotal.append(render(format_line(s, col_width_score, fixed_head_pad=1), Colors.BOLD + Colors.WHITE))
    
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("Upper Subtotal", col_width_cat, fixed_head_pad=1), Colors.BOLD + Colors.WHITE), end='')
    for r in rendered_player_upper_subtotal:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type2()

    print_section(players, "下半区 (Lower Section)", 6, 13, col_width_cat, col_width_score, current_player_idx)

    print_separator_type3()

    rendered_player_ybonus = []
    for p in players:
        s = f"+{p.yahtzee_bonus}" if p.yahtzee_bonus > 0 else "0"
        color = Colors.YELLOW + Colors.BOLD if p.yahtzee_bonus > 0 else Colors.WHITE

        rendered_player_ybonus.append(
            render(format_line(s, col_width_score, fixed_head_pad=1), color)
        )
    
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("Yahtzee Bonus (快艇奖励)", col_width_cat, fixed_head_pad=1), Colors.YELLOW), end='')
    for r in rendered_player_ybonus:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type3()

    lower_sub_row = render("║", Colors.BLUE + Colors.BOLD)
    lower_sub_row += render(" Lower Subtotal", Colors.BOLD + Colors.WHITE) + " " * (col_width_cat - 16)
    
    rendered_player_lower_subtotal = []
    for p in players:
        s = str(p.get_lower_total())
        rendered_player_lower_subtotal.append(render(format_line(s, col_width_score, fixed_head_pad=1), Colors.BOLD + Colors.WHITE))

    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("Lower Subtotal", col_width_cat, fixed_head_pad=1), Colors.BOLD + Colors.WHITE), end='')
    for r in rendered_player_lower_subtotal:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print_separator_type2()

    rendered_player_total = [render(format_line(str(p.get_total()), col_width_score, fixed_head_pad=1), Colors.BOLD + Colors.YELLOW) for p in players]
    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line("GRAND TOTAL (总分)", col_width_cat, fixed_head_pad=1), Colors.BOLD + Colors.YELLOW), end='')
    for r in rendered_player_total:
        print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
    print(render("║", Colors.BLUE + Colors.BOLD))

    print(render("╚" + "═" * (total_width - 2) + "╝", Colors.BLUE + Colors.BOLD))
    print()

def print_section(players, section_title, start_idx, end_idx, col_width_cat, col_width_score, current_player_idx):
    """打印一个分区的得分行"""
    total_width = col_width_cat + len(players) * col_width_score + 4

    print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line(section_title, total_width-2, fixed_head_pad=1), Colors.BLUE + Colors.BOLD) +\
          render("║", Colors.BLUE + Colors.BOLD))
    
    print(render("╠" +\
                 "═" * col_width_cat +\
                 "╤" +\
                 "╤".join(["═" * col_width_score for _ in range(len(players))]) +\
                 "╣"
          , Colors.BLUE + Colors.BOLD))

    for i in range(start_idx, end_idx):
        key, name_en, name_ch, _ = CATEGORIES[i]
        cat_display = f" {i+1:2d}. {name_en} ({name_ch})"
        print(render("║", Colors.BLUE + Colors.BOLD) +\
            render(format_line(cat_display, col_width_cat, fixed_head_pad=1), Colors.WHITE), end='')
    
        rendered_player_scores = []
        for p_idx, p in enumerate(players):
            val = p.scores[key]
            if val is None:
                s = "-"
                color = Colors.GRAY
            else:
                s = str(val)
                if val > 0:
                    color = Colors.GREEN + Colors.BOLD
                else:
                    color = Colors.RED

            if current_player_idx is not None and p_idx == current_player_idx and val is None:
                rendered_player_scores.append(
                    render(" >", Colors.MAGENTA + Colors.BOLD) +\
                    render(format_line(f'{s:<3}', col_width_score-2, fixed_head_pad=0), color)
                )
            else:
                rendered_player_scores.append(
                    render(format_line(s, col_width_score, fixed_head_pad=1), color)
                )
        for r in rendered_player_scores:
            print(render("│", Colors.BLUE + Colors.BOLD) + r, end='')
        print(render("║", Colors.BLUE + Colors.BOLD))

def print_rank(players):
    ranked = sorted(players, key=lambda p: -p.get_total())
    print(render("  ==========  排  行  榜  ==========", Colors.YELLOW + Colors.BOLD))
    print(render("  " + "-" * 42, Colors.YELLOW))
    medals = ["[1]", "[2]", "[3]"]
    for i, p in enumerate(ranked):
        medal = medals[i] if i < 3 else "   "
        name = render(p.name, Colors.CYAN + Colors.BOLD)
        score = render(str(p.get_total()), Colors.GREEN + Colors.BOLD)
        ai_tag = render(" [AI]", Colors.MAGENTA) if p.is_ai else ""
        print(f"  {medal}  第{i+1}名: {name:<20s} 总分: {score:>5s} 分 {ai_tag}")

    if len(ranked) >= 2 and ranked[0].get_total() == ranked[1].get_total():
        print()
        print(render("  平局！双方势均力敌！", Colors.MAGENTA + Colors.BOLD))
    else:
        winner = ranked[0]
        print()
        if winner.is_ai:
            print(render("  电脑获胜！再接再厉！", Colors.MAGENTA + Colors.BOLD))
        else:
            print(render(f"  恭喜{winner.name}获胜了！", Colors.GREEN + Colors.BOLD))
    print()

def print_final_results(players):
    """打印最终结果"""
    clear_screen()
    width = 80

    print(render("╔" + "═" * (width - 2) + "╗", Colors.YELLOW + Colors.BOLD))
    title = "游戏结束 最终结果"
    print(render("║", Colors.YELLOW + Colors.BOLD) +\
            render(format_line(title, width - 2), Colors.YELLOW + Colors.BOLD) +\
        render("║", Colors.YELLOW + Colors.BOLD))
    print(render("╚" + "═" * (width - 2) + "╝", Colors.YELLOW + Colors.BOLD))
    print()

    print_scorecard(players)
    print_rank(players)


# ========== AI策略 ==========
def ai_choose_keep(dice, roll_count):
    """AI选择保留哪些骰子"""
    counts = {n: dice.count(n) for n in range(1, 7)}
    sorted_nums = sorted(counts.items(), key=lambda x: (-x[1], -x[0]))

    kept = [False] * 5

    if roll_count >= 2:
        return [True] * 5

    if sorted_nums[0][1] == 5:
        return [True] * 5

    sorted_unique = sorted(set(dice))
    if sorted_unique == [1, 2, 3, 4, 5] or sorted_unique == [2, 3, 4, 5, 6]:
        return [True] * 5

    straights = [{1, 2, 3, 4}, {2, 3, 4, 5}, {3, 4, 5, 6}]
    for s in straights:
        if s.issubset(set(dice)):
            dice_set = list(s)
            used = [False] * 5
            for num in dice_set:
                for i in range(5):
                    if not used[i] and dice[i] == num:
                        kept[i] = True
                        used[i] = True
                        break
            return kept

    best_num, best_count = sorted_nums[0]
    if best_count >= 3:
        for i in range(5):
            if dice[i] == best_num:
                kept[i] = True
        second_num, second_count = sorted_nums[1]
        if second_count == 2:
            for i in range(5):
                if dice[i] == second_num:
                    kept[i] = True
        return kept

    if best_count == 2:
        for i in range(5):
            if dice[i] == best_num:
                kept[i] = True
        second_num, second_count = sorted_nums[1]
        if second_count == 2:
            for i in range(5):
                if dice[i] == second_num:
                    kept[i] = True
        return kept

    sorted_indices = sorted(range(5), key=lambda i: -dice[i])
    for i in sorted_indices[:3]:
        kept[i] = True

    return kept

def ai_choose_category(player, dice):
    """AI选择得分类别，返回最优选择的key"""
    available = player.available_categories()

    best_key = None
    best_score = -999

    for key in available:
        score = calculate_score(key, dice)
        weight = 1.0

        if key == "yahtzee" and score == 50:
            weight = 10.0
        elif key == "yahtzee" and score == 0:
            weight = 0.1

        if key == "lg_straight" and score > 0:
            weight = 2.0
        if key == "sm_straight" and score > 0:
            weight = 1.5
        if key == "full_house" and score > 0:
            weight = 1.8

        if key in CATEGORY_KEYS[:6]:
            num = CATEGORY_KEYS.index(key) + 1
            expected = num * 3
            if score >= expected:
                weight = 2.0
            weight += (num - 1) * 0.1

        upper_used = sum(1 for k in CATEGORY_KEYS[:6] if player.scores[k] is not None)
        if upper_used < 6 and key in CATEGORY_KEYS[:6] and score > 0:
            weight += 1.0

        if key in ["three_of_kind", "four_of_kind", "chance"] and score < 15:
            weight = 0.5

        if len(available) <= 3:
            weight = 1.0

        total = score * weight
        if total > best_score:
            best_score = total
            best_key = key

    return best_key

# ========== 玩家输入 ==========
def get_input(prompt, valid_func=None):
    """获取用户输入，可带验证"""
    while True:
        try:
            choice = input(prompt).strip()
            if valid_func is None or valid_func(choice):
                return choice
            else:
                print(render("  无效输入，请重试！", Colors.RED))
        except (EOFError, KeyboardInterrupt):
            print()
            print(render("\n  游戏已退出。", Colors.YELLOW))
            sys.exit(0)

def player_choose_keep(player, keep_str=''):
    """玩家选择保留哪些骰子"""
    if keep_str:
        print(render("  玩家选择保留: " + keep_str, Colors.CYAN))
    else:
        print(render("  输入要保留的骰子编号 (1-5)，可多选", Colors.CYAN))
        print(render("  输入d+要保留的骰子编号 (1-5)，递增保留，可多选", Colors.CYAN))
        print(render("  直接回车 = 全部重掷；输入 'all/a' = 保留全部。", Colors.CYAN))

    while True:
        if keep_str:
            choice = keep_str
        else:
            choice = get_input(render("  选择保留: ", Colors.YELLOW + Colors.BOLD))

        ## 全部重掷
        if choice == '':
            player.kept = [False] * 5
            return
        
        ## 全部保留
        if choice.lower() in ['all', 'a']:
            player.kept = [True] * 5
            return

        try:
            indices = []
            chars = choice.replace(',', '').replace(' ', '').lower()
            delta_mode = True if 'd' in chars else False
            if delta_mode:
                chars = chars.replace('d', '')
            
            chars = re.findall(r'\d', chars)
            for ch in chars:
                n = int(ch)
                if 1 <= n <= 5:
                    indices.append(n - 1)
                else:
                    raise ValueError
            indices = list(set(indices)) # 去重
            if delta_mode:
                for i in indices:
                    player.kept[i] = True #保留前一轮的设置，在此基础上递增保留
            else:
                player.kept = [i in indices for i in range(5)] #全部重新赋值，相当于前一轮设置了保留的也要重新设置一遍
            return
        except ValueError:
            print(render("  请输入 1-5 之间的数字！", Colors.RED))

def player_choose_category(player, dice):
    """玩家选择得分类别"""
    print(render("  当前骰子得分预览 (仅可用类别):", Colors.MAGENTA + Colors.BOLD))
    available = player.available_categories()

    preview_lines = []
    for idx, (key, name, *_) in enumerate(CATEGORIES):
        if key in available:
            score = calculate_score(key, dice)
            num = idx + 1
            short = name.split(" (")[0]
            if score > 0:
                line = f"    {num:2d}. {short:<18s} -> {render(str(score), Colors.GREEN + Colors.BOLD)} 分"
            else:
                line = f"    {num:2d}. {short:<18s} -> {render(str(score), Colors.RED)} 分"
            preview_lines.append(line)

    half = (len(preview_lines) + 1) // 2
    for i in range(half):
        left = preview_lines[i]
        right = preview_lines[i + half] if i + half < len(preview_lines) else ""
        print(f"{left}    {right}")
    print()

    print(render("  输入得分项编号 (1-13) 填写该类别；", Colors.CYAN))
    print(render("  只有未填写的类别可以选择！", Colors.CYAN))

    while True:
        choice = get_input(render("  选择类别编号: ", Colors.YELLOW + Colors.BOLD))

        try:
            num = int(choice)
            if 1 <= num <= 13:
                key = CATEGORY_KEYS[num - 1]
                if key in available:
                    return key
                else:
                    print(render("  该类别已填写过！", Colors.RED))
            else:
                print(render("  请输入 1-13 之间的编号！", Colors.RED))
        except ValueError:
            print(render("  请输入有效的数字！", Colors.RED))

# ========== 游戏主循环 ==========
def print_game_screen(players, current_idx, turn_num):
    width = 80
    """打印完整的游戏画面"""
    clear_screen()
    print_header()
    print_turn_info(players[current_idx], turn_num)

    print(render("║", Colors.BLUE + Colors.BOLD) +\
          render(format_line("==================  骰子区  ==================", width-2), Colors.MAGENTA + Colors.BOLD) +\
          render("║", Colors.BLUE + Colors.BOLD))
    print(render("║" + " " * (width - 2) + "║", Colors.BLUE + Colors.BOLD))

    print_dice_row(players[current_idx].dice, players[current_idx].kept)
    print_roll_info(players[current_idx].roll_count, players[current_idx].roll_count < 3)

    print_scorecard(players, current_idx)

def do_roll_animation(player, count=3):
    """简单的投掷动画效果"""
    for _ in range(count):
        for i in range(5):
            if not player.kept[i]:
                player.dice[i] = random.randint(1, 6)
        print("\r" + render("  掷骰中... " + " ".join("*+"[random.randint(0,1)] for _ in range(5)), Colors.YELLOW), end="", flush=True)
        time.sleep(0.15)
    print()

def player_turn(player, players, current_idx, turn_num):
    """玩家（人）的一回合"""
    player.reset_turn()

    print_game_screen(players, current_idx, turn_num)
    if not player.is_ai:
        input(render("  按 [Enter] 开始投掷骰子...", Colors.CYAN + Colors.BOLD))
    do_roll_animation(player)
    player.roll_count = 1  # 手动记录，因为动画里直接修改了骰子

    for reroll in range(2):
        print_game_screen(players, current_idx, turn_num)
        print(render("  投掷完成！", Colors.GREEN + Colors.BOLD))
        print()

        if player.roll_count < 3:
            if not player.is_ai:
                print(render("  =============== 选择阶段 ===============", Colors.BLUE + Colors.BOLD))
                print(render(f"  当前投掷次数: {player.roll_count}/3  (剩余 {3 - player.roll_count} 次机会)", Colors.WHITE))
                print()

                valid_choice = False
                while not valid_choice:
                    choice_str = get_input(render("  [R] 重掷选择 / [K] 保留全部计分 / [S] 刷新界面 / [H] 查看规则: ", Colors.YELLOW + Colors.BOLD))
                    choice = re.findall(r'[rksh]', choice_str.lower())
                    if choice:
                        choice = choice[0]
                    else:
                        continue

                    keep_str = choice_str.replace(choice,'')
                    if choice == 'h':
                        show_detailed_rules()
                        print_game_screen(players, current_idx, turn_num)
                        continue
                    elif choice == 'r':
                        player_choose_keep(player, keep_str)
                        kept_count = sum(player.kept)
                        if kept_count == 5:
                            print(render("  全部保留了，直接计分！", Colors.YELLOW))
                            valid_choice = True
                            break
                        do_roll_animation(player)
                        player.roll_count += 1
                        valid_choice = True
                    elif choice == 'k':
                        player.kept = [True] * 5
                        player.roll_count += 1 # 本次投掷也算数
                        valid_choice = True
                    elif choice == 's':
                        print_game_screen(players, current_idx, turn_num)
                    else:
                        print(render("  请选择 R、K、S 或 H", Colors.RED))
            else:
                print(render(f"  AI 正在思考 (第{reroll+1}轮)...", Colors.MAGENTA + Colors.BOLD))
                time.sleep(0.8)
                player.kept = ai_choose_keep(player.dice, player.roll_count)
                if sum(player.kept) < 5 and player.roll_count < 3:
                    kept_dice = [player.dice[i] for i in range(5) if player.kept[i]]
                    reroll_dice = [player.dice[i] for i in range(5) if not player.kept[i]]
                    print(render(f"  AI 保留: {kept_dice}  重掷: {reroll_dice}", Colors.MAGENTA))
                    do_roll_animation(player)
                    player.roll_count += 1
                else:
                    print(render(f"  AI 选择保留全部骰子并计分", Colors.MAGENTA))
                    break
        else:
            print(render("  已达最大投掷次数 (3次)，必须选择得分！", Colors.YELLOW))
            break

    print_game_screen(players, current_idx, turn_num)
    print(render("  =============== 计分阶段 ===============", Colors.BLUE + Colors.BOLD))
    print()

    if not player.is_ai:
        key = player_choose_category(player, player.dice)
    else:
        print(render("  AI 正在选择得分类别...", Colors.MAGENTA + Colors.BOLD))
        time.sleep(1.0)
        key = ai_choose_category(player, player.dice)

    score = calculate_score(key, player.dice)

    # 无论用户选了什么类别，只要yahtzee再次出现，都会获得奖励100分
    if calc_yahtzee(player.dice) == 50 and player.scores.get("yahtzee") == 50:
        player.yahtzee_bonus += 100
        print(render("  *** 额外Yahtzee！奖励 +100 分！***", Colors.YELLOW + Colors.BOLD))

    player.scores[key] = score
    cat_name = next(ct[1] for ct in CATEGORIES if ct[0] == key)

    print_game_screen(players, current_idx, turn_num)
    print()
    if score > 0:
        print(render(f"  OK {player.name} 在 [{cat_name}] 获得 {score} 分！", Colors.GREEN + Colors.BOLD))
    else:
        print(render(f"  -- {player.name} 在 [{cat_name}] 得 0 分", Colors.RED))

    if not player.is_ai:
        input(render("\n  按 [Enter] 继续...", Colors.CYAN))

def show_menu():
    """显示主菜单"""
    clear_screen()
    width = 78
    print(render("╔" + "═" * (width - 2) + "╗", Colors.CYAN + Colors.BOLD))
    title = " YAHTZEE  快  艇  骰  子 "
    pad = (width - 2 - len(title)) // 2
    print(render("║", Colors.CYAN + Colors.BOLD) + " " * pad + render(title, Colors.WHITE + Colors.BOLD) + " " * (width - 6 - pad - len(title)) + render("║", Colors.CYAN + Colors.BOLD))
    print(render("╚" + "═" * (width - 2) + "╝", Colors.CYAN + Colors.BOLD))
    print()

    print(render("  游戏规则简介：", Colors.YELLOW + Colors.BOLD))
    rules = [
        "  - 每回合最多掷 3 次骰子，可选择保留部分骰子",
        "  - 共 13 个得分类别，每轮必须选择一个未选过的类别",
        "  - 上半区(1-6点)总和 >=63 时奖励 +35 分",
        "  - 5 颗全同，即Yahtzee（快艇），首次 50 分，再次 +100",
        "  - 13 个回合结束后，总分最高者获胜！",
    ]
    for r in rules:
        print(render(r, Colors.WHITE))
    print()

    print(render("  ============= 选择游戏模式 =============", Colors.BLUE + Colors.BOLD))
    print()
    print(render("    [1] 人机对战  (玩家 vs 电脑AI)", Colors.GREEN + Colors.BOLD))
    print(render("    [2] 双人对战  (玩家1 vs 玩家2)", Colors.MAGENTA + Colors.BOLD))
    print(render("    [3] 查看详细得分规则", Colors.CYAN))
    print(render("    [4] 退出游戏", Colors.RED))
    print()
    print(render("  ========================================", Colors.BLUE + Colors.BOLD))
    print()

def show_detailed_rules():
    """显示详细规则"""
    clear_screen()
    width = 80
    text = f'╔{"═" * (width - 2)}╗'
    print(render(text, Colors.CYAN + Colors.BOLD))
    title = "详细得分规则"
    print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line(title, width-2), Colors.YELLOW + Colors.BOLD) + render("║", Colors.CYAN + Colors.BOLD))

    print(render(f'╠{"═" * (width - 2)}╣', Colors.CYAN + Colors.BOLD))

    print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line("【上半区 Upper Section】", width-2, fixed_head_pad=2), Colors.BLUE + Colors.BOLD) + render("║", Colors.CYAN + Colors.BOLD))
    print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line("-"*50, width-2, fixed_head_pad=2), Colors.BLUE) + render("║", Colors.CYAN + Colors.BOLD))
    
    upper_rules = [
        (" 1. Ones    (一点)", "所有骰子中点数为 1 的总和"),
        (" 2. Twos    (二点)", "所有骰子中点数为 2 的总和"),
        (" 3. Threes  (三点)", "所有骰子中点数为 3 的总和"),
        (" 4. Fours   (四点)", "所有骰子中点数为 4 的总和"),
        (" 5. Fives   (五点)", "所有骰子中点数为 5 的总和"),
        (" 6. Sixes   (六点)", "所有骰子中点数为 6 的总和"),
        ("    Bonus   (奖励)", "上半区总分 >= 63 -> 奖励 +35 分"),
    ]
    for name, desc in upper_rules:
        print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line(name, 28, fixed_head_pad=4), Colors.GREEN + Colors.BOLD) + render(format_line(desc, width-30, fixed_head_pad=6) , Colors.WHITE) + render("║", Colors.CYAN + Colors.BOLD))
    print(render(f'║{" " * (width - 2)}║', Colors.CYAN + Colors.BOLD))

    print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line("【下半区 Lower Section】", width-2, fixed_head_pad=2), Colors.BLUE + Colors.BOLD) + render("║", Colors.CYAN + Colors.BOLD))
    print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line("-"*50, width-2, fixed_head_pad=2), Colors.BLUE) + render("║", Colors.CYAN + Colors.BOLD))
    
    lower_rules = [
        (" 7. 3 of a Kind (三条)", "至少 3 颗相同 -> 5 颗总和"),
        (" 8. 4 of a Kind (四条)", "至少 4 颗相同 -> 5 颗总和"),
        (" 9. Full House  (葫芦)", "3 颗相同 + 2 颗相同 -> 固定 25 分"),
        ("10. Sm. Straight(小顺子)", "4 颗连续数字 -> 固定 30 分"),
        ("11. Lg. Straight(大顺子)", "5 颗连续数字 -> 固定 40 分"),
        ("12. Yahtzee    (快艇)", "5 颗全同 -> 固定 50 分，再中 +100"),
        ("13. Chance     (机会)", "无限制 -> 5 颗总和"),
    ]
    for name, desc in lower_rules:
        print(render("║", Colors.CYAN + Colors.BOLD) + render(format_line(name, 28, fixed_head_pad=4), Colors.GREEN + Colors.BOLD) + render(format_line(desc, width-30, fixed_head_pad=6) , Colors.WHITE) + render("║", Colors.CYAN + Colors.BOLD))
    print(render(f'║{" " * (width - 2)}║', Colors.CYAN + Colors.BOLD))

    print(render(f'╚{"═" * (width - 2)}╝', Colors.CYAN + Colors.BOLD))
    input(render("\n  按 [Enter] 返回...", Colors.CYAN + Colors.BOLD))

def game(mode):
    """启动游戏"""
    if mode == 1:
        p1 = Player("玩家", is_ai=False)
        p2 = Player("电脑AI", is_ai=True)
        players = [p1, p2]
    else:
        p1 = Player("玩家1", is_ai=False)
        p2 = Player("玩家2", is_ai=False)
        players = [p1, p2]

    for turn in range(1, 14):
        for idx, player in enumerate(players):
            if player.is_complete():
                continue
            player_turn(player, players, idx, turn)

    print_final_results(players)
    input(render("  按 [Enter] 返回主菜单...", Colors.CYAN + Colors.BOLD))

def main():
    """主入口"""
    if os.name == 'nt':
        os.system('chcp 65001 >nul 2>&1')

    while True:
        show_menu()
        choice = get_input(render("  请输入选项 [1-4]: ", Colors.YELLOW + Colors.BOLD),
                          lambda x: x in ['1', '2', '3', '4'])
        mode = None
        if choice == '4':
            print()
            print(render("  感谢游玩，再见！", Colors.GREEN))
            sys.exit(0)
        elif choice == '1':
            mode = 1
        elif choice == '2':
            mode = 2
        elif choice == '3':
            show_detailed_rules()
        
        if mode is not None:
            try:
                background_sound = LoopPlayer()
                background_sound.start()
                game(mode=mode)
            except Exception as ex:
                print(ex)
            finally:
                background_sound.stop()
            

if __name__ == "__main__":
    main()
