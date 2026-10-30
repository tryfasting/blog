---
title: argparse 위치 인자와 옵션 인자 구분하기
date: 2026-10-30
description: "argparse 인자는 입력할 때 이름 앞에 대시(-)가 있는지 여부와, 반드시 입력해야 하는지 여부라는 독립된 두 기준으로 나뉜다."
tags: [python, argparse]
draft: false
---

## 한 줄 요약

argparse 인자는 **입력할 때 이름 앞에 대시(`-`)가 있는지**와 **인자를 반드시 입력해야 하는지**라는 두 기준으로 나뉘고, 두 기준은 서로 독립적이다.

**인자 입력 시 대시(`-`) 유무**

| 종류 | 대시(`-`) | 식별 방법 | 예 |
|:---|:---|:---|:---|
| 위치 인자(positional) | 없음 | 입력 순서 | `milk` |
| 옵션 인자(optional) | 있음 | 이름표(`-p`, `--priority`) | `-p high` |

**인자의 필수 입력 여부**

| 종류 | 반드시 입력해야 함 | 생략 가능 |
|:---|:---:|:---:|
| 위치 인자 | O | `nargs`로 허용 |
| 옵션 인자 | `required=True` 지정 시 | O |

"옵션 인자"는 대시로 구분한다는 뜻이지, 생략할 수 있다는 뜻이 아니다.

## 예시

```python
import argparse

parser = argparse.ArgumentParser(prog="main.py")
parser.add_argument("item")                    # positional: 반드시 입력
parser.add_argument("-p", default="low")       # option: 생략 가능
parser.add_argument("--db", required=True)     # option: 반드시 입력
args = parser.parse_args()
```

```text
$ main.py milk --db a.db
Namespace(item='milk', p='low', db='a.db')

$ main.py --db a.db -p high milk       # 옵션은 위치가 자유롭다
Namespace(item='milk', p='high', db='a.db')

$ main.py --db a.db                    # 위치 인자 누락
error: the following arguments are required: item

$ main.py milk                         # 필수 옵션 누락
error: the following arguments are required: --db
```

관련 글: [argparse 서브파서로 명령어별 인자 나누기](../python-argparse-subparsers/)
