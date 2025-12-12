# 内部設計書

## 1. 概要

本ドキュメントは、CUI TODOリスト管理アプリケーションの内部構造、データフロー、および関数型プログラミング技術の適用方法について定義する。

## 2. アーキテクチャ

副作用をアプリケーションの境界に押し出す「Functional Core, Imperative Shell」アプローチを採用する。

*   **Functional Core (純粋な領域)**:
    *   アプリケーションの中心ロジック。TODOリストの状態遷移を扱う。
    *   すべての関数は純粋関数であり、参照透過性を持つ。
    *   副作用（ファイルI/O、コンソール入出力）を一切含まない。
*   **Imperative Shell (不純な境界)**:
    *   ユーザー入力の受付、画面への出力、ファイルへの状態保存など、副作用を伴う処理を担当する。
    *   Functional Coreを呼び出し、その結果を外界に反映させる。

```mermaid
graph TD
    subgraph Imperative Shell
        A[ユーザー入力] --> B[コマンド解析];
        B --> C[Core関数呼び出し];
        E[新しい状態] --> F[画面描画];
        E --> G[ファイル保存];
    end
    subgraph Functional Core
        C -- 引数: 現在の状態, コマンド -- D{状態遷移関数};
        D -- 戻り値 -- E;
    end
    D -- データ構造 -- H[Immutableなデータ];
```

## 3. データ構造

`typing.NamedTuple` を使用して、イミュータブルなデータ構造を定義する。

```python
from typing import NamedTuple, List, Optional

class Task(NamedTuple):
    id: int
    title: str
    is_done: bool

class AppState(NamedTuple):
    tasks: List[Task]
    next_id: int
```
*   `Task`: 個々のTODOタスクを表す。
*   `AppState`: アプリケーション全体の状態を表す。状態の変更は、この `AppState` の新しいインスタンスを生成することで行われる。

## 4. 主要な関数（Functional Core）

Functional Coreは、`AppState` を受け取り、新しい `AppState` を返す純粋関数群で構成される。

| 関数名 | 型シグネチャ | 説明 |
| :--- | :--- | :--- |
| `add_task` | `(AppState, str) -> AppState` | 新しいタスクを追加した新しい状態を返す。 |
| `update_task`| `(AppState, int, bool) -> Optional[AppState]` | 指定IDのタスクの状態を更新した新しい状態を返す。IDが存在しない場合は`None`を返す。 |
| `remove_task`| `(AppState, int) -> Optional[AppState]` | 指定IDのタスクを削除した新しい状態を返す。IDが存在しない場合は`None`を返す。 |
| `format_tasks`| `(AppState) -> str` | 状態をユーザー向けの文字列にフォーマットする。 |

## 5. 関数型プログラミング技術の活用

### 5.1. モナド

副作用や文脈を安全に扱うためにモナドの概念を導入する。

*   **Maybeモナド**:
    *   値が存在しない可能性を明示的に扱うために使用する。
    *   `update_task` や `remove_task` は、存在しないタスクIDが指定された場合に `None` (Nothing) を返すことで、エラー処理を呼び出し元に委ねる。これにより、`if`文のネストを防ぎ、パイプライン的な処理を可能にする。
    *   `Optional[T]` を `Maybe[T]` と見立てて利用する。

*   **IOモナド**:
    *   ファイル読み込み/書き込みやコンソールI/Oといった副作用を値としてカプセル化する。
    *   これにより、副作用の実行を `main` 関数（Imperative Shellの最も外側）まで遅延させ、Functional Coreの純粋性を保つ。
    *   PythonにはネイティブなIOモナドはないため、`Callable[[], T]` のような単純なラッパーでその振る舞いを模倣する。

    **IOモナドの実装例:**
    ```python
    from typing import TypeVar, Callable, Generic

    A = TypeVar('A')
    B = TypeVar('B')

    class IO(Generic[A]):
        def __init__(self, effect: Callable[[], A]):
            self.effect = effect

        def map(self, f: Callable[[A], B]) -> 'IO[B]':
            return IO(lambda: f(self.effect()))

        def flat_map(self, f: Callable[[A], 'IO[B]']) -> 'IO[B]':
            return IO(lambda: f(self.effect()).effect())

        def run(self) -> A:
            return self.effect()
    ```

### 5.2. デコレータ

横断的関心事を分離するためにデコレータを活用する。

*   **`@log_action`**: 関数の呼び出しと結果をロギングするデコレータ。
*   **`@persist_state`**: 状態を変更する関数（`add_task`など）が実行された後、新しい状態をファイルに保存する副作用をトリガーするデコレータ。これはImperative Shell側で適用される。

### 5.3. カリー化と部分適用

`functools.partial` を用いて関数の再利用性を高める。
例えば、特定のフォーマットでタスクをフィルタリングする関数を動的に生成する。

```python
from functools import partial

def filter_tasks(tasks: List[Task], status: bool) -> List[Task]:
    return [task for task in tasks if task.is_done == status]

# 部分適用を使って、完了済みタスク/未完了タスクを取得する関数を生成
get_done_tasks = partial(filter_tasks, status=True)
get_undone_tasks = partial(filter_tasks, status=False)
```

### 5.4. 遅延評価

Pythonのジェネレータやイテレータ（`map`, `filter`が返すもの）を活用し、不要な計算を避ける。
タスクリストの処理において、中間リストを生成せず、必要な時点で要素を評価するパイプラインを構築する。

```python
# 中間リストを作らずに、最初の未完了タスクのタイトルを大文字で取得する
first_undone_title_upper = next(
    (task.title.upper() for task in app_state.tasks if not task.is_done),
    "No undone tasks"
)
```

## 6. データフロー（メインループ）

アプリケーションのメインループは以下のようになる。IOモナドで副作用を合成し、最後に `run()` で実行する。

```mermaid
graph TD
    Start --> A[IO(read_file)];
    A --> B{flat_map: file_content -> state};
    B --> C[IO(get_user_input)];
    C --> D{map: input -> command};
    D --> E{flat_map: command -> new_state};
    subgraph "Functional Core"
        E -- 純粋関数を適用 --> F[compute_new_state];
    end
    F --> G[IO(write_file(new_state))];
    G --> H[IO(print_to_console(new_state))];
    H --> Loop{Loop or Exit?};
    Loop -- Loop --> C;
    Loop -- Exit --> End;
```
