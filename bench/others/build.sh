#!/bin/sh
# Build the other encoders as libraries with bwebp's `bwebp_file`, for frontier.c, and those that write
# animations with a `bwebp_film`, for films.c. usage: bench/others/build.sh OUT
# Needs Blood, cargo, go and dotnet. The effort picks the encoder and its level: 100 x which, plus the level.
#   rs    1 image-webp, 2 zenwebp, 3 webp-rust, 4 oxideav-webp
#   go    5 nativewebp, 6 kolesa-team/go-webp, 7 akazwz/webp (0 default, 1 fastest), 8 webp-go-pure
#   cs    ImageSharp, image    Blood's own image package: no number in front
set -e
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; out=$(cd "$1" && pwd); work=$(mktemp -d); cp -R "$here"/* "$work"; cd "$work"
(cd rust && cargo build --release --locked && cp target/release/libothers.dylib "$out/rs.dylib")
cd go
get() { git init -q "../$1" && git -C "../$1" fetch -q --depth 1 "https://github.com/$2" "$3" && git -C "../$1" checkout -q FETCH_HEAD; }
get nativewebp HugoSmits86/nativewebp 732aa4ca729d1f9dc2068158af309e260792cb67
get pure SeriousBug/webp-go-pure 75d274a01bc93d4fc5faeed0e40821fe50757294
get akazwz akazwz/webp 872c20b377fe8e128812f7da1a553d46835f5122
get kolesa kolesa-team/go-webp d5ea480c1bed578554480818b9aed85f57945c41
cat > go.mod <<'M'
module wrap

go 1.27

require (
	github.com/HugoSmits86/nativewebp v0.0.0
	github.com/SeriousBug/webp-go-pure v0.0.0
	github.com/akazwz/webp v0.0.0
	github.com/kolesa-team/go-webp/v2 v2.0.0
)

replace github.com/HugoSmits86/nativewebp => ../nativewebp

replace github.com/SeriousBug/webp-go-pure => ../pure

replace github.com/akazwz/webp => ../akazwz

replace github.com/kolesa-team/go-webp/v2 => ../kolesa
M
go mod tidy && go build -buildmode=c-shared -o "$out/go.dylib" .
cd ../csharp && dotnet publish -r osx-arm64 -c Release -o out && cp out/cs.dylib "$out/cs.dylib"
cd ../image && git clone -q --depth 1 --branch v0.0.19 https://github.com/anomalyco/blood source && cp -R source/pkg/image image && rm image/*_tests.blood && sed -i '' '/test_deps/d' image/package.blood
echo 'Workspace { members: ["app", "image"] }' > workspace.blood && blood build app.main --release --opt 3 --emit cdylib -o "$out/image.dylib"
