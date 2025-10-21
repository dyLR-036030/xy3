import argparse
import random
import sys
import re
from fractions import Fraction
from typing import List, Tuple, Set


class ArithmeticExpression:
    """算术表达式类"""

    def __init__(self, value=None, left=None, right=None, operator=None):
        self.value = value  # 对于叶子节点，存储数值
        self.left = left  # 左子树
        self.right = right  # 右子树
        self.operator = operator  # 运算符

    def is_leaf(self):
        return self.left is None and self.right is None

    def evaluate(self) -> Fraction:
        """计算表达式的值"""
        if self.is_leaf():
            return self.value

        left_val = self.left.evaluate()
        right_val = self.right.evaluate()

        if self.operator == '+':
            return left_val + right_val
        elif self.operator == '-':
            result = left_val - right_val
            if result < 0:
                raise ValueError("计算结果不能为负数")
            return result
        elif self.operator == '×':
            return left_val * right_val
        elif self.operator == '÷':
            if right_val == 0:
                raise ValueError("除数不能为零")
            result = left_val / right_val
            # 检查除法结果是否为真分数
            if result.numerator >= result.denominator and result.denominator != 1:
                raise ValueError("除法结果必须为真分数")
            return result

    def to_string(self, parent_precedence=0) -> str:
        """将表达式转换为字符串"""
        if self.is_leaf():
            return self.format_number(self.value)

        # 定义运算符优先级
        precedence = {'+': 1, '-': 1, '×': 2, '÷': 2}

        left_str = self.left.to_string(precedence[self.operator])
        right_str = self.right.to_string(precedence[self.operator])

        # 根据优先级决定是否加括号
        current_precedence = precedence[self.operator]
        need_parentheses = current_precedence < parent_precedence

        result = f"{left_str} {self.operator} {right_str}"
        if need_parentheses:
            result = f"({result})"

        return result

    @staticmethod
    def format_number(number: Fraction) -> str:
        """格式化数字输出"""
        if number.denominator == 1:
            return str(number.numerator)

        integer_part = number.numerator // number.denominator
        numerator = number.numerator % number.denominator

        if integer_part == 0:
            return f"{numerator}/{number.denominator}"
        else:
            return f"{integer_part}'{numerator}/{number.denominator}"

    def get_canonical_form(self) -> str:
        """获取表达式的规范形式，用于去重"""
        if self.is_leaf():
            return str(self.value)

        left_canonical = self.left.get_canonical_form()
        right_canonical = self.right.get_canonical_form()

        # 对于加法和乘法，对操作数排序以实现规范化
        if self.operator in ['+', '×']:
            if left_canonical > right_canonical:
                left_canonical, right_canonical = right_canonical, left_canonical

        return f"({left_canonical}{self.operator}{right_canonical})"


class ExpressionGenerator:
    """表达式生成器"""

    def __init__(self, range_max: int):
        self.range_max = range_max
        self.generated_expressions: Set[str] = set()

    def generate_number(self) -> Fraction:
        """生成一个数字（自然数或真分数）"""
        if random.random() < 0.3 and self.range_max > 2:  # 30%的概率生成分数，确保范围足够
            denominator = random.randint(2, min(10, self.range_max - 1))
            numerator = random.randint(1, denominator - 1)
            if random.random() < 0.2 and self.range_max > 5:  # 20%的概率生成带分数
                integer_part = random.randint(1, min(5, self.range_max // 2))
                return Fraction(integer_part * denominator + numerator, denominator)
            else:
                return Fraction(numerator, denominator)
        else:
            return Fraction(random.randint(0, min(10, self.range_max - 1)))

    def generate_expression(self, max_operators: int) -> ArithmeticExpression:
        """生成一个算术表达式"""
        if max_operators == 0:
            return ArithmeticExpression(value=self.generate_number())

        operator = random.choice(['+', '-', '×', '÷'])

        # 随机分配运算符数量
        left_operators = random.randint(0, max_operators - 1)
        right_operators = max_operators - 1 - left_operators

        left_expr = self.generate_expression(left_operators)
        right_expr = self.generate_expression(right_operators)

        # 对于减法和除法，需要确保条件满足
        attempts = 0
        while attempts < 10:  # 限制尝试次数避免无限循环
            try:
                if operator == '-':
                    # 确保左值 >= 右值
                    if left_expr.evaluate() >= right_expr.evaluate():
                        break
                    else:
                        # 交换左右表达式
                        left_expr, right_expr = right_expr, left_expr
                        if left_expr.evaluate() >= right_expr.evaluate():
                            break
                elif operator == '÷':
                    # 确保除法结果是真分数
                    left_val = left_expr.evaluate()
                    right_val = right_expr.evaluate()
                    if right_val != 0 and 0 < left_val / right_val < 1:
                        break
                else:
                    break

                # 如果条件不满足，重新生成右表达式
                right_expr = self.generate_expression(right_operators)
                attempts += 1
            except (ValueError, ZeroDivisionError):
                right_expr = self.generate_expression(right_operators)
                attempts += 1
        else:
            # 如果多次尝试失败，改用加法
            operator = '+'

        return ArithmeticExpression(left=left_expr, right=right_expr, operator=operator)

    def generate_unique_expression(self, max_attempts=100) -> Tuple[ArithmeticExpression, Fraction]:
        """生成唯一的表达式"""
        for _ in range(max_attempts):
            try:
                num_operators = random.randint(1, 3)
                expr = self.generate_expression(num_operators)
                value = expr.evaluate()
                canonical_form = expr.get_canonical_form()

                if canonical_form not in self.generated_expressions:
                    self.generated_expressions.add(canonical_form)
                    return expr, value
            except (ValueError, ZeroDivisionError) as e:
                continue

        # 如果无法生成唯一表达式，返回一个简单的表达式
        simple_expr = ArithmeticExpression(value=self.generate_number())
        return simple_expr, simple_expr.evaluate()


class MathExerciseGenerator:
    """数学题目生成器"""

    def __init__(self, range_max: int):
        self.range_max = max(2, range_max)  # 确保范围至少为2
        self.generator = ExpressionGenerator(self.range_max)

    def generate_exercises(self, count: int) -> List[Tuple[str, str]]:
        """生成指定数量的题目和答案"""
        exercises = []

        for i in range(count):
            try:
                expr, answer = self.generator.generate_unique_expression()
                exercise_str = f"{expr.to_string()} ="
                answer_str = ArithmeticExpression.format_number(answer)
                exercises.append((exercise_str, answer_str))
                print(f"已生成第 {i + 1}/{count} 个题目")
            except Exception as e:
                print(f"生成第 {i + 1} 个题目时出错: {e}")
                # 生成一个简单的备用题目
                num = self.generator.generate_number()
                simple_expr = ArithmeticExpression(value=num)
                exercise_str = f"{simple_expr.to_string()} ="
                answer_str = ArithmeticExpression.format_number(num)
                exercises.append((exercise_str, answer_str))

        return exercises

    def save_to_files(self, exercises: List[Tuple[str, str]], exercise_file: str, answer_file: str):
        """保存题目和答案到文件"""
        with open(exercise_file, 'w', encoding='utf-8') as f:
            for i, (exercise, _) in enumerate(exercises, 1):
                f.write(f"{i}. {exercise}\n")

        with open(answer_file, 'w', encoding='utf-8') as f:
            for i, (_, answer) in enumerate(exercises, 1):
                f.write(f"{i}. {answer}\n")

    def check_answers(self, exercise_file: str, answer_file: str) -> Tuple[List[int], List[int]]:
        """检查答案文件"""
        try:
            with open(exercise_file, 'r', encoding='utf-8') as f:
                exercises_lines = f.readlines()

            with open(answer_file, 'r', encoding='utf-8') as f:
                answers_lines = f.readlines()
        except FileNotFoundError as e:
            print(f"文件不存在: {e}")
            return [], []

        # 提取题目和答案内容
        exercises = []
        answers = []

        for line in exercises_lines:
            if '. ' in line:
                exercises.append(line.split('. ', 1)[1].strip())
            else:
                exercises.append(line.strip())

        for line in answers_lines:
            if '. ' in line:
                answers.append(line.split('. ', 1)[1].strip())
            else:
                answers.append(line.strip())

        if len(exercises) != len(answers):
            print("题目文件和答案文件行数不匹配")
            return [], []

        correct_indices = []
        wrong_indices = []

        for i, (exercise, user_answer) in enumerate(zip(exercises, answers)):
            try:
                # 移除题目中的等号并计算正确答案
                expr_str = exercise.replace('=', '').strip()
                correct_value = self.evaluate_expression_safe(expr_str)
                correct_answer = self.format_number_for_check(correct_value)

                if user_answer == correct_answer:
                    correct_indices.append(i + 1)  # 题目编号从1开始
                else:
                    wrong_indices.append(i + 1)
            except Exception as e:
                print(f"检查第 {i + 1} 题时出错: {e}")
                wrong_indices.append(i + 1)

        return correct_indices, wrong_indices

    def evaluate_expression_safe(self, expr_str: str) -> Fraction:
        """安全地计算表达式值"""
        # 替换运算符为Python可识别的形式
        expr_str = expr_str.replace('×', '*').replace('÷', '/')
        # 处理带分数：将 a'b/c 转换为 a + b/c
        expr_str = re.sub(r"(\d+)'(\d+)/(\d+)", r"(\1 + \2/\3)", expr_str)

        try:
            # 使用Fraction确保精确计算
            # 创建一个安全的环境，只允许使用Fraction
            safe_dict = {'Fraction': Fraction}
            # 将表达式中的所有数字转换为Fraction
            expr_str = self.convert_numbers_to_fractions(expr_str)
            result = eval(expr_str, {"__builtins__": {}}, safe_dict)

            # 确保结果是Fraction类型
            if isinstance(result, (int, float)):
                result = Fraction(result).limit_denominator()
            return result
        except Exception as e:
            raise ValueError(f"无法计算表达式: {expr_str}, 错误: {e}")

    def convert_numbers_to_fractions(self, expr_str: str) -> str:
        """将表达式中的所有数字转换为Fraction"""
        # 匹配整数
        expr_str = re.sub(r'\b(\d+)\b', r'Fraction("\1")', expr_str)
        # 匹配分数
        expr_str = re.sub(r'\b(\d+)/(\d+)\b', r'Fraction("\1/\2")', expr_str)
        return expr_str

    def format_number_for_check(self, number) -> str:
        """格式化数字用于检查，确保处理Fraction和浮点数"""
        if isinstance(number, Fraction):
            return ArithmeticExpression.format_number(number)
        elif isinstance(number, (int, float)):
            # 将整数或浮点数转换为Fraction
            fraction = Fraction(number).limit_denominator()
            return ArithmeticExpression.format_number(fraction)
        else:
            raise ValueError(f"无法格式化数字类型: {type(number)}")


def main():
    parser = argparse.ArgumentParser(description='小学四则运算题目生成器')
    parser.add_argument('-n', type=int, help='生成题目的数量')
    parser.add_argument('-r', type=int, help='数值范围（必须参数）')
    parser.add_argument('-e', type=str, help='题目文件路径')
    parser.add_argument('-a', type=str, help='答案文件路径')

    args = parser.parse_args()

    if args.r is None and (args.e is None or args.a is None):
        print("错误：必须使用 -r 参数指定数值范围，或使用 -e 和 -a 检查答案")
        parser.print_help()
        sys.exit(1)

    if args.n is not None:
        # 生成模式
        if args.n <= 0:
            print("错误：题目数量必须为正整数")
            sys.exit(1)

        if args.r is None:
            print("错误：生成模式必须使用 -r 参数指定数值范围")
            parser.print_help()
            sys.exit(1)

        if args.n > 10000:
            print("警告：题目数量超过10000，生成可能需要较长时间")

        print(f"正在生成 {args.n} 个题目，数值范围: 0-{args.r}...")
        generator = MathExerciseGenerator(args.r)
        exercises = generator.generate_exercises(args.n)

        exercise_file = "Exercises.txt"
        answer_file = "Answers.txt"

        generator.save_to_files(exercises, exercise_file, answer_file)

        print(f"题目已保存到: {exercise_file}")
        print(f"答案已保存到: {answer_file}")
        print(f"成功生成 {len(exercises)} 个题目")

    elif args.e is not None and args.a is not None:
        # 检查模式
        print(f"正在检查答案...")
        # 对于检查模式，范围参数不是必须的
        generator = MathExerciseGenerator(10)  # 使用默认范围
        correct_indices, wrong_indices = generator.check_answers(args.e, args.a)

        with open("Grade.txt", 'w', encoding='utf-8') as f:
            f.write(f"Correct: {len(correct_indices)} ({', '.join(map(str, correct_indices))})\n")
            f.write(f"Wrong: {len(wrong_indices)} ({', '.join(map(str, wrong_indices))})\n")

        print(f"检查结果已保存到: Grade.txt")
        print(f"正确: {len(correct_indices)} 题")
        print(f"错误: {len(wrong_indices)} 题")

    else:
        print("错误：请指定生成模式(-n和-r)或检查模式(-e和-a)")
        parser.print_help()


if __name__ == "__main__":
    main()
