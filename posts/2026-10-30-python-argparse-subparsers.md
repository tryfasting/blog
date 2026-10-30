---
title: argparse 서브파서로 명령어별 인자 나누기
date: 2026-10-30
description: "서브파서는 메인 파서 안에 붙는 독립된 파서로, 명령어마다 자기 인자만 관리하게 해 준다."
tags: [python, argparse]
draft: false
---

## 한 줄 요약

서브파서는 메인 파서 안에 붙는 독립된 파서로, `add`·`remove` 같은 명령어마다 자기 인자만 관리하게 해 준다.

## 예시

```python
import argparse

parser = argparse.ArgumentParser(prog="main.py")            # main parser (기본 활성)
parser.add_argument("-v", action="store_true")              # main parser의 인자 (option)
sub = parser.add_subparsers(dest="cmd")                     # dest="cmd": 입력한 명령어를 args.cmd에 저장

add = sub.add_parser("add")                                 # subparser 1 (command: "add")
add.add_argument("item", help="item name to add")           # subparser 1의 인자 (positional)
add.add_argument("-p", default="low", help="priority")      # subparser 1의 인자 (option)

remove = sub.add_parser("remove")                           # subparser 2 (command: "remove")
remove.add_argument("count", type=int)                      # subparser 2의 인자 (positional)
remove.add_argument("-f", action="store_true")              # subparser 2의 인자 (option)

args = parser.parse_args()
```

```shell
# 메인 파서 인자: -v / 서브파서 호출(command): add / 서브파서(add) 인자: milk, -p high
$ main.py -v add milk -p high
Namespace(v=True, cmd='add', item='milk', p='high')

# 메인 파서 인자: -v / 서브파서 호출(command): remove / 서브파서(remove) 인자: 3, -f
$ main.py -v remove 3 -f
Namespace(v=True, cmd='remove', count=3, f=True)

# 메인 파서 인자: 없음 / 서브파서 호출(command): add / 서브파서(add) 인자: milk (-p는 기본값 low)
$ main.py add milk
Namespace(v=False, cmd='add', item='milk', p='low')

# 에러: add 호출 뒤에는 add 서브파서의 인자만 올 수 있음 (-v는 메인 파서의 인자라 인식 못 함)
$ main.py add milk -v
main.py: error: unrecognized arguments: -v
```

## 배운 점

### 왜 서브파서를 쓰는가

* 모든 명령어의 인자를 한 파서에 넣으면 `remove milk -p high`처럼 말이 안 되는 조합도 통과한다.
* 명령어별로 파서를 나누면 인자 검사와 `--help`도 명령어별로 따로 동작한다.
* 서브파서도 완전한 파서라서 [위치 인자와 옵션 인자 규칙](../python-argparse-arguments/)이 그대로 적용된다.

### `add_subparsers`와 `add_parser`는 역할이 다르다

서브파서는 **분배기(갈림길) 설치**와 **개별 서브파서 등록** 두 단계로 만든다.

| 단계 | 메서드 | 하는 일 |
|:---|:---|:---|
| 1 | `parser.add_subparsers()` | 메인 파서에 명령어 단어를 읽어 서브파서로 길을 트는 **분배기(갈림길)**를 설치한다 |
| 2 | `sub.add_parser("add")` | 분배기에 `add` 명령어용 **서브파서**(`ArgumentParser`)를 하나 추가한다 |

* 갈림길은 파서당 하나만 만들 수 있으므로 `add_subparsers`는 한 번만 호출한다.
* 각 명령어가 받을 인자는 `add_parser`가 돌려준 서브파서에 `add_argument`로 붙인다.

```text
parser                      <- 메인 파서 (여기에 메인 파서의 인자를 붙임)
  └─ sub = add_subparsers() <- 서브파서 분배기(갈림길)
       ├─ add = sub.add_parser("add")        <- 서브파서 1 (여기에 add의 인자를 붙임)
       └─ remove = sub.add_parser("remove")  <- 서브파서 2 (여기에 remove의 인자를 붙임)
```

### 명령어(command)로 서브파서를 호출하고 인자를 넘긴다

```text
main.py  -v              add                   milk  -p high
───────  ──              ───                   ─────────────
메인 파서  메인 파서의 인자  서브파서 호출(command)   호출된 서브파서(add)의 인자
(기본 활성) (옵션 인자)                             (위치 인자 + 옵션 인자)
```

* **메인 파서는 따로 호출할 필요가 없다.** 프로그램(`main.py`)을 실행하면 메인 파서가 기본으로 동작하므로 곧바로 메인 파서의 인자(`-v`)를 입력한다.
* **서브파서는 명령어(`command`)로 호출해야 동작한다.** 여러 서브파서(`add`, `remove`) 중 실행할 대상을 명령어 단어(`add`)로 호출하면 그때부터 해당 서브파서가 동작한다.
* **각 파서 뒤에 붙는 값들이 그 파서의 인자(`args`)다.** 명령어 단어(`add`) 앞의 `-v`는 메인 파서의 인자이고, 명령어 단어 뒤의 `milk -p high`는 모두 호출된 `add` 서브파서의 인자다.
* 따라서 메인 파서의 인자(`-v`)를 서브파서 호출(`add`) 뒤에 쓰면, `add` 서브파서는 자기 인자가 아니라서 인식하지 못하고 에러를 낸다.

### 결과 객체와 도움말

* 결과 객체에는 메인 파서 인자, `dest`로 저장한 명령어 이름(`cmd='add'`), 그리고 호출된 서브파서의 인자만 담긴다. 호출하지 않은 `remove`의 인자(`count`, `f`)는 결과 객체에 없다.
* `main.py --help`는 메인 파서만, `main.py add --help`는 `add`만 보여 준다. 목록의 한 줄 설명은 `add_parser("add", help=...)`로 정한다.

### 실행 함수 연결

명령어마다 `set_defaults(func=...)`로 실행할 함수를 달아 두면 `if args.cmd == ...` 분기 없이 `args.func(args)` 한 줄로 실행된다.

```python
def run_add(args):
    print(f"add {args.item} ({args.p})")

add.set_defaults(func=run_add)

args = parser.parse_args()
args.func(args)
```

명령어 이름 자체가 필요할 때는 `dest`로 저장한 속성을 읽는다.

관련 글: [argparse 위치 인자와 옵션 인자 구분하기](../python-argparse-arguments/)
