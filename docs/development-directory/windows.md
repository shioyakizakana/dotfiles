# 開発ディレクトリ運用規約 — Windows固有規約

## 1. 目的・適用対象

[OS共通規約](common.md) をWindowsネイティブ環境で実装する方法を定める。PowerShell、Git Bash等を使用するWindows上の開発を対象とする。WSL内でLinuxとして開発する場合は [Linux規約](linux.md) を適用する。

## 2. ホームと配置

ユーザープロファイルを基準とする。通常は `C:\Users\<user>` だが、固定パスを前提としない。PowerShellでは `$HOME` または `$env:USERPROFILE` を利用する。

```text
%USERPROFILE%\
├── 00-mydev\
│   ├── repo\
│   ├── workspace\
│   │   ├── scratch\
│   │   ├── sandbox\
│   │   └── experiments\
│   ├── archive\
│   └── data\
└── tmp\
```

## 3. 初期化スクリプト

Windows PowerShell 5.1およびPowerShell 7で利用できる構文を基本とする。既存ディレクトリを削除せず、繰り返し実行可能とする。

```powershell
$ErrorActionPreference = 'Stop'

$directories = @(
    '00-mydev\repo'
    '00-mydev\workspace\scratch'
    '00-mydev\workspace\sandbox'
    '00-mydev\workspace\experiments'
    '00-mydev\archive'
    '00-mydev\data'
    'tmp'
)

foreach ($relativePath in $directories) {
    $path = Join-Path -Path $HOME -ChildPath $relativePath
    New-Item -ItemType Directory -Path $path -Force | Out-Null
}
```

## 4. Git・ghq

ghqを利用する場合は、ディレクトリの準備とGit設定の更新を別に行う。chezmoi管理のGit設定は[Linux規約に記載したルートの選択](linux.md#git-ghq)と同じ方式で、新ルートを優先しながら既存の旧ルートも参照する。

```powershell
git config --global --get-all ghq.root
ghq root --all
```

## 5. AppDataとの関係

`%APPDATA%`、`%LOCALAPPDATA%` 等はアプリケーション用領域であり、開発ツリーとは分離する。PowerShellでは `$env:APPDATA`、`$env:LOCALAPPDATA` で参照する。

設定のソースをGit管理する場合は[共通規約のrepo方針と例外](common.md#repository-layout)に従い、実際の適用先とは区別する。アプリケーションが自動生成した設定、キャッシュ、状態データを無条件に開発ツリーへ移動しない。

## 6. 一時ディレクトリ

`%TEMP%`、`%TMP%` はOSやアプリケーションが使用する一時領域であり、本規約の管理対象外とする。PowerShellでは `$env:TEMP`、`$env:TMP` で参照する。

`$HOME\tmp` はユーザー管理の開発用一時領域とする。OSの一時領域の代替として環境変数を恒久的に変更することは要求しない。

## 7. OneDriveとの関係

開発ツリーは原則としてOneDrive等の自動同期領域外に配置する。特にrepo、workspace、tmpでは大量の小ファイル、Gitの内部ファイル、生成物、一時ファイルの同期による負荷や競合を避ける。

dataやarchiveを同期する場合は、データの機密性、容量、同期競合、復旧方法を個別に検討する。同期はバックアップの代替とはみなさない。

## 8. 複数ドライブ

容量・性能等の理由で別ドライブへ配置してもよい。

```text
C:\Users\<user>\repo\
D:\workspace\
D:\archive\
```

この場合も共通規約の分類を維持する。実際の配置先を設定として明示し、初期化スクリプトやghq設定等に反映する。上記の初期化例はホーム配下に集約する標準構成を対象とする。

## 9. ファイルシステムとOS間互換性

Windowsの予約名（CON、NUL、AUX等）、禁止文字、末尾の空白・ピリオドを避ける。大文字小文字だけが異なるファイル名を作らない。深すぎるディレクトリ構造は避け、長いパスへの対応状況を使用ツールごとに確認する。

WSLとWindowsの双方から同じリポジトリを操作する場合は、改行、権限、リンク、Git設定、ファイルシステムの違いを考慮する。

## 10. 実装方針と優先関係

管理用スクリプトには原則としてPowerShellを使用する。ユーザー名やドライブレターを直接埋め込まず、環境変数や設定値、Join-Pathを利用する。

Downloads、AppData、OSの一時領域、システム管理領域は開発ツリーとは区別する。本規約と共通規約が矛盾する場合は共通規約を優先する。
