# プログラム解説ドキュメント

## 1. 概要

本ドキュメントは、関数型プログラミングの原則に基づいてPythonで開発されたCUI TODOリスト管理アプリケーションの構造、設計、および実装の詳細について解説する。

## 2. アーキテクチャと設計思想

本アプリケーションは **「Functional Core, Imperative Shell」** という設計パターンを採用している。これは、アプリケーションのロジックを副作用のない純粋な関数群（Functional Core）と、副作用（コンソール入出力、ファイルI/Oなど）を扱う不純な層（Imperative Shell）に明確に分離するアプローチである。

```mermaid
graph TD
    subgraph Imperative Shell (main.py)
        A[ユーザー入力] --> B[コマンド解析];
        B --> C[Core関数呼び出し];
        E[新しい状態] --> F[画面描画];
        E --> G[ファイル保存];
    end
    subgraph Functional Core (core.py)
        C -- 引数: 現在の状態, コマンド -- D{状態遷移関数};
        D -- 戻り値 -- E;
    end
    D -- データ構造 -- H[Immutableなデータ];
```

*   **`src/todo/core.py` (Functional Core)**:
    *   アプリケーションのビジネスロジックを担当する。
    *   状態 (`AppState`) を受け取り、新しい状態を返す**純粋関数**のみで構成される。
    *   副作用を一切含まないため、予測可能でテストが非常に容易である。BDDのテストは主にこのコア部分を対象としている。

*   **`src/todo/main.py` (Imperative Shell)**:
    *   プログラムの起動、ユーザー入力の受付、`core`の関数の呼び出し、結果の表示、ファイルへの保存といった、すべての副作用をこの層に押し込めている。
    *   副作用を安全に扱うため、**IOモナド**という概念を導入している。

## 3. 関数型プログラミング技術の活用例

### 3.1. イミュータビリティ（不変性）

アプリケーションの状態はすべて `typing.NamedTuple` で定義されたイミュータブルなデータ構造で表現される。

**`core.py` より:**
```python
class Task(NamedTuple):
    id: int
    title: str
    is_done: bool

class AppState(NamedTuple):
    tasks: List[Task]
    next_id: int
    error_message: Optional[str] = None
```

状態を変更する際は、元のデータを書き換えるのではなく、`_replace()` メソッドを使って**新しい状態オブジェクトを生成**する。これにより、意図しない状態の変更を防ぎ、プログラムの振る舞いを追跡しやすくしている。

**`core.py` の `add_task` 関数より:**
```python
def add_task(state: AppState, title: str) -> AppState:
    new_task = Task(id=state.next_id, title=title, is_done=False)
    # 元のstateは変更せず、新しいstateを返す
    return state._replace(
        tasks=state.tasks + [new_task],
        next_id=state.next_id + 1,
        error_message=None
    )
```

### 3.2. IOモナドによる副作用の分離

ファイルI/OやコンソールI/Oといった副作用は、プログラムの純粋性を損なう主要な要因である。本アプリケーションでは、これらの副作用を `IO` というクラスでカプセル化し、その実行をプログラムの最外層（`main`関数）まで遅延させている。

**`main.py` のIOモナド実装:**
```python
class IO(Generic[A]):
    def __init__(self, effect: Callable[[], A]):
        self.effect = effect
    # ... map, flat_map ...
    def run(self) -> A:
        return self.effect()
```
`IO` オブジェクトは、実行されるべき副作用（`effect`関数）を値として保持するコンテナである。`run()` メソッドが呼び出されるまで、副作用は実行されない。

`map` や `flat_map` を使うことで、IOの文脈を保ったまま、純粋な関数を適用したり、IO処理を安全に連結したりすることができる。

**`main.py` の `main` 関数での利用例:**
```python
def main():
    # 処理の連鎖をIOモナドで構築する
    initial_io = read_file().map(json_to_state).flat_map(main_loop)

    # 副作用の実行はここ一度だけ！
    initial_io.run()
```
このコードは「ファイルを読み込み(`read_file`)、その内容を状態に変換し(`map(json_to_state)`)、その状態でメインループを開始する(`flat_map(main_loop)`)」という一連の処理を宣言的に記述している。実際のファイル読み込みが発生するのは、最後に `run()` が呼び出された時である。

### 3.3. 高階関数とデコレータ（発展的なアイデア）

当初の設計では、ログ出力や永続化をデコレータで実装する案があった。これは、関数の振る舞いを動的に変更できる高階関数の一例である。

例えば、以下のようなデコレータを `main.py` 側に実装することで、`core` の純粋性を保ったまま横断的な関心事を追加できる。

```python
#
# 注意：これは実装案であり、現在のコードには含まれていません。
#
def persist_after(func):
    @wraps(func)
    def wrapper(state, *args, **kwargs):
        # 元の純粋関数を実行
        new_state = func(state, *args, **kwargs)
        # 副作用（ファイル保存）を実行
        (write_file(state_to_json(new_state))).run()
        return new_state
    return wrapper

# 利用例
# pure_add_task = core.add_task
# impure_add_task_with_persistence = persist_after(pure_add_task)
```

### 3.4. カリー化と部分適用

`functools.partial` を使うことで、既存の関数から新しい関数を簡単に作り出すことができる。これは、特定の引数を固定して関数の再利用性を高めるテクニックである。
（今回の実装では直接的な使用箇所は少ないが、設計思想として重要）

## 4. BDD（ふるまい駆動開発）による開発プロセス

本アプリケーションの開発は、BDDのアプローチに沿って進められた。

1.  **振る舞いの定義 (`.feature` ファイル)**:
    最初に `tests/features/todo_app.feature` に、ユーザーの視点からアプリケーションの振る舞いを自然言語（Gherkin記法）で記述した。

2.  **テストコードの実装 (`test_*.py`)**:
    次に、フィーチャーファイルの各ステップに対応するテストコードを `tests/step_defs/test_todo_app.py` に記述した。この時点では、実装が存在しないためテストは失敗する（**Red**）。

3.  **機能の実装 (`core.py`)**:
    テストがパスするように、`src/todo/core.py` に最小限のビジネスロジックを実装した。すべてのテストがパスする状態を目指した（**Green**）。

4.  **リファクタリング**:
    コードの品質を向上させるためのリファクタリングを行う。

このサイクルを繰り返すことで、要求される振る舞いを満たすことがテストによって常に保証された、堅牢なソフトウェアを効率的に開発することができた。

## 5. アプリケーションの実行方法

1.  **依存ライブラリのインストール（初回のみ）**:
    `pytest` と `pytest-bdd` はテスト時にのみ必要。アプリケーションの実行自体には追加のライブラリは不要。

    ```bash
    pip install pytest pytest-bdd
    ```

2.  **アプリケーションの実行**:
    以下のコマンドでアプリケーションを起動する。

    ```bash
    python -m src.todo.main
    ```

3.  **操作コマンド**:
    起動すると、現在のタスクリストとコマンドプロンプトが表示される。以下のコマンドで操作できる。
    *   `add <タスク内容>`: タスクを追加
    *   `done <タスクID>`: タスクを完了にする
    *   `undone <タスクID>`: タスクを未完了に戻す
    *   `remove <タスクID>`: タスクを削除
    *   `list`: タスクリストを再表示
    *   `exit`: アプリケーションを終了

データは、アプリケーションと同じディレクトリに `todo_data.json` というファイル名で自動的に保存・読み込みされる。