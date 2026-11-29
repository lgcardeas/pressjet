# Install Pressjet Beta 1

[Download v0.1.0-beta.1](https://github.com/tonysantana1492/pressjet/releases/tag/v0.1.0-beta.1) · [Benchmark explorer](https://tonysantana1492.github.io/pressjet/#benchmarks) · [Six practical guides](https://tonysantana1492.github.io/pressjet/blog/)

The GitHub prerelease distributes the Linux x86-64 and ARM64 executables, both Node renderer packages, the TypeScript/JavaScript SDK, a Python wheel and source archive, and Go and PHP SDK archives. The HTTP document format stays at version 1. Keep the binary, SDK and optional HTML worker on matching beta versions.

## Print your first PDF

From a Linux shell with GitHub CLI, run:

```sh
tag=v0.1.0-beta.1
name="pressjet-$tag-$(uname -m)-unknown-linux-musl"
gh release download "$tag" -R tonysantana1492/pressjet \
  -p "$name.tar.gz" -p "$name.tar.gz.sha256"
sha256sum -c "$name.tar.gz.sha256"
tar xzf "$name.tar.gz"
printf '%s\n' '{"type":"document","properties":{},"children":[{"type":"page","properties":{"size":"A4"},"children":[{"type":"text","properties":{},"children":["My first Pressjet PDF"]}]}]}' > hello.json
"./$name/pressjet" --version
"./$name/pressjet" render hello.json -o hello.pdf
```

The same executable can run as a service. Set a secret key of at least 32 characters, then run `"./$name/pressjet" serve`. The native OCI image is `ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1`. Bind it to loopback for local testing:

```sh
export PRESSJET_API_KEY="$(openssl rand -hex 32)"
docker run --rm -p 127.0.0.1:8080:8080 -e PRESSJET_API_KEY \
  ghcr.io/tonysantana1492/pressjet:0.1.0-beta.1
```

For an offline or registry-free installation, download the two matching `*-image-v0.1.0-beta.1-amd64.tar.gz` (or `arm64`) release assets and run `docker load -i FILE.tar.gz` for each. They load under the same versioned image names.

For HTML, Beta 1 needs the API and the isolated `ghcr.io/tonysantana1492/pressjet-html:0.1.0-beta.1` worker deployed together. The [self-hosting guide](self-hosting.md#print-existing-html) covers the private socket, Compose build, attached resources, print CSS and PDF/UA-1. Builds after Beta 1 compile HTML inside the API with the native engine and use that service only for requests that set `"engine": "reference"`. The repository also includes [Kubernetes configuration](../deploy/kubernetes.yaml).

## Choose an SDK

**Node.js 22+ / TypeScript.** For a Linux app with local export, install the SDK and the matching platform package from the release. Use `arm64` on 64-bit ARM and `x64` on x86-64. The HTTP client can run separately from the renderer.

```sh
release=https://github.com/tonysantana1492/pressjet/releases/download/v0.1.0-beta.1
arch=$(node -p 'process.arch')
npm install "$release/pressjet-0.1.0-beta.1.tgz" "$release/pressjet-linux-$arch-0.1.0-beta.1.tgz"
printf '%s\n' '{"pages":[{"label":"First dispatch"}]}' > data.json
./node_modules/.bin/pressjet-template render dispatch-slips data.json dispatch.pdf
```

**Python 3.11+.** Install the universal wheel into your virtual environment. Point the HTTP client at your running service.

```sh
python -m pip install https://github.com/tonysantana1492/pressjet/releases/download/v0.1.0-beta.1/pressjet-0.1.0b1-py3-none-any.whl
```

**Go 1.26+.** Use the module tag from your Go project.

```sh
go get github.com/tonysantana1492/pressjet/sdks/go@v0.1.0-beta.1
```

**PHP 8.3+.** With Composer and ext-curl, use the release archive as a local path repository. Set the explicit package version because the extracted directory has no Git tags.

```sh
gh release download v0.1.0-beta.1 -R tonysantana1492/pressjet -p pressjet-php-v0.1.0-beta.1.zip
unzip -q pressjet-php-v0.1.0-beta.1.zip -d packages/pressjet
composer config repositories.pressjet '{"type":"path","url":"packages/pressjet","options":{"versions":{"pressjet/pressjet":"0.1.0-beta.1"}}}'
composer require pressjet/pressjet:0.1.0-beta.1
```

The release includes `SHA256SUMS` for all binary and SDK archives. Download it alongside your chosen files and run `sha256sum --ignore-missing -c SHA256SUMS`. Each SDK guide includes working examples for the authenticated HTTP API. [TypeScript](../sdks/typescript/README.md) · [Python](../sdks/python/README.md) · [Go](../sdks/go/README.md) · [PHP](../sdks/php/README.md)

## Evaluate the beta

Use a representative document, check extracted text and page breaks, and measure a complete export. The public service benchmark uses 21 warm sequential requests per configuration on one logical CPU. The four competing renderers handle the same invoice contents. Agent token costs and local CLI memory use have their own measurements. [Method and raw observations](../bench/competitors/README.md) · [Agent results](../reports/pdf-agent-benchmark.md)

Report issues with the version, input format, expected output and a synthetic reproduction. [Issue tracker](https://github.com/tonysantana1492/pressjet/issues)
