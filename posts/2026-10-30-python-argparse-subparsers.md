---
title: argparse 서브파서로 명령어별 인자 나누기
date: 2026-10-30
description: "서브파서는 메인 파서 안에 붙는 독립된 파서로, 명령어마다 자기 인자만 관리하게 해 준다."
tags: [python, argparse]
draft: false
---

## 한 줄 요약

서브파서는 메인 파서 안에 붙는 독립된 파서로, `add`나 `remove` 같은 명령어마다 자기 인자만 관리하게 해 준다.

## 예시

```python
import argparse

parser = argparse.ArgumentParser(prog="main.py")
parser.add_argument("-v", action="store_true")          # 메인 파서 옵션
sub = parser.add_subparsers(dest="cmd")                 # 입력한 명령어를 args.cmd에 저장

add = sub.add_parser("add")                             # add 서브파서
add.add_argument("item", help="item name to add")
add.add_argument("-p", default="low", help="priority")

remove = sub.add_parser("remove")                       # remove 서브파서
remove.add_argument("count", type=int)
remove.add_argument("-f", action="store_true")

args = parser.parse_args()
```

```shell
# 메인 파서 옵션(-v) + add 명령어 + add의 인자
$ main.py -v add milk -p high
Namespace(v=True, cmd='add', item='milk', p='high')

# 메인 파서 옵션(-v) + remove 명령어 + remove의 인자
$ main.py -v remove 3 -f
Namespace(v=True, cmd='remove', count=3, f=True)

# 메인 파서 옵션 생략, -p는 기본값 low 적용
$ main.py add milk
Namespace(v=False, cmd='add', item='milk', p='low')

# 에러: 메인 파서 옵션(-v)을 add 뒤에 쓰면 add가 인식하지 못함
$ main.py add milk -v
main.py: error: unrecognized arguments: -v
```

## 배운 점

### 왜 서브파서를 쓰는가

- 모든 명령어의 인자를 한 파서에 몰아넣으면 `remove milk -p high`처럼 말이 안 되는 조합도 통과한다.
- 명령어별로 파서를 나누면 인자 검사와 `--help` 출력도 명령어마다 따로 동작한다.
- 서브파서도 독립된 파서이므로 [위치 인자와 옵션 인자 규칙](../python-argparse-arguments/)이 그대로 적용된다.

### add_subparsers와 add_parser의 역할

서브파서는 **분배기 설치**와 **개별 서브파서 등록** 두 단계로 만든다.

| 단계 | 메서드 | 하는 일 |
|:---|:---|:---|
| 1 | `parser.add_subparsers()` | 메인 파서에 명령어를 분기할 분배기를 설치한다 |
| 2 | `sub.add_parser("add")` | 분배기에 `add` 명령어용 서브파서를 하나 추가한다 |

- 분배기는 파서당 하나만 둘 수 있으므로 `add_subparsers()`는 한 번만 호출한다.
- 각 명령어가 받을 인자는 `add_parser()`가 돌려준 서브파서에 `add_argument()`로 붙인다.

```text
parser                         # 메인 파서 (공통 옵션 부착)
 └─ sub = add_subparsers()     # 분배기 (파서당 1개)
     ├─ add = sub.add_parser("add")
     └─ remove = sub.add_parser("remove")
```

### 명령어로 서브파서를 호출하고 인자 넘기기

```text
main.py  -v      add       milk -p high
│        │       │         └─ add 서브파서의 인자
│        │       └─ 실행할 서브파서 지정 (명령어)
│        └─ 메인 파서의 옵션 인자
└─ 메인 파서 (기본 활성)
```

- **메인 파서는 바로 동작한다.** 프로그램을 실행하면 메인 파서가 기본으로 활성화되므로, 공통 옵션 `-v`는 명령어 앞에 곧바로 적는다.
- **서브파서는 명령어로 호출한다.** 등록된 서브파서 중 실행할 이름(`add` 또는 `remove`)을 적어야 그때부터 해당 서브파서가 동작한다.
- **인자는 자기 파서 바로 뒤에 붙는다.** 명령어 앞의 `-v`는 메인 파서가, 명령어 뒤의 `milk -p high`는 호출된 add 서브파서가 처리한다.

> **주의:** 메인 파서 옵션 `-v`를 명령어 뒤에 적으면 에러가 난다. `main.py add milk -v`처럼 쓰면 add 서브파서가 `-v`를 자기 인자로 해석하려다 실패한다.

### 파싱 결과와 도움말

- **결과 객체(`Namespace`)**: 메인 파서 인자, `dest`에 저장된 명령어 이름(`cmd='add'`), 그리고 호출된 서브파서의 인자만 담긴다. 호출하지 않은 remove의 인자는 포함되지 않는다.
- **도움말(`--help`)**: `main.py --help`는 메인 파서와 명령어 목록만, `main.py add --help`는 add 서브파서의 인자만 보여 준다. 목록에 뜨는 한 줄 설명은 `add_parser("add", help=...)`로 지정한다.

### 실행 함수 연결

명령어마다 `set_defaults(func=...)`로 실행할 함수를 달아 두면 `if args.cmd == ...` 분기 없이 `args.func(args)` 한 줄로 실행할 수 있다.

```python
def run_add(args):
    print(f"add {args.item} ({args.p})")

add.set_defaults(func=run_add)

args = parser.parse_args()
args.func(args)
```

명령어 이름 자체가 필요할 때는 `dest`로 지정한 속성을 읽으면 된다.

관련 글: [argparse 위치 인자와 옵션 인자 구분하기](../python-argparse-arguments/)
