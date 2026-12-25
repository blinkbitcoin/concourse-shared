FROM python:3.11-bookworm@sha256:18d373e126e39c29c6d38e71e2f19ca66636568318fc95c7849c462b7f9d3d64 AS trust-base

# Build from the repository root so all images use the same admission gate.
COPY images/trust /usr/local/lib/ci-trust
RUN apt-get -o APT::Update::Error-Mode=any update \
  && apt-get install -y --no-remove --no-install-recommends python3 ca-certificates curl \
  && /usr/bin/python3 /usr/local/lib/ci-trust/verify.py refresh

FROM trust-base AS final

RUN apt-get update \
  && apt-get install -y bash curl wget tar git gettext jq perl \
  && apt-get clean

RUN wget https://github.com/mikefarah/yq/releases/download/v4.17.2/yq_linux_386.tar.gz -O - |\
  tar xz && mv yq_linux_386 /usr/bin/yq

ARG GIT_CLIFF_VERSION=1.2.0
RUN wget https://github.com/orhun/git-cliff/releases/download/v${GIT_CLIFF_VERSION}/git-cliff-${GIT_CLIFF_VERSION}-x86_64-unknown-linux-gnu.tar.gz \
  && tar -zxvf git-cliff-${GIT_CLIFF_VERSION}-x86_64-unknown-linux-gnu.tar.gz \
  && mv git-cliff-${GIT_CLIFF_VERSION}/git-cliff /usr/local/bin \
  && chmod +x /usr/local/bin/git-cliff \
  && rm -rf ./git-cliff-*

ARG HELM_VERSION=3.8.0
RUN wget https://get.helm.sh/helm-v${HELM_VERSION}-linux-amd64.tar.gz \
  && tar -zxvf helm-v${HELM_VERSION}-linux-amd64.tar.gz \
  && mv linux-amd64/helm /usr/local/bin \
  && chmod +x /usr/local/bin/helm \
  && rm -rf linux-amd64 helm-*

ARG CR_VERSION=1.6.0
RUN wget https://github.com/helm/chart-releaser/releases/download/v${CR_VERSION}/chart-releaser_${CR_VERSION}_linux_amd64.tar.gz \
  && tar -zxvf chart-releaser_${CR_VERSION}_linux_amd64.tar.gz \
  && mv cr /usr/local/bin \
  && chmod +x /usr/local/bin/cr \
  && rm LICENSE README.md

ARG KUBECTL_VERSION=v1.21.9
ARG KUBECTL_SHASUM=195d5387f2a6ca7b8ab5c2134b4b6cc27f29372f54b771947ba7c18ee983fbe6
RUN curl -LO https://dl.k8s.io/release/$KUBECTL_VERSION/bin/linux/amd64/kubectl \
  && echo "$KUBECTL_SHASUM  kubectl" | sha256sum -c \
  && chmod +x ./kubectl \
  && mv ./kubectl /usr/local/bin

# Cache repository, used frequently during chart releasing
RUN helm repo add bitnami https://charts.bitnami.com/bitnami

# Setup Committer information
RUN git config --global user.email "202112752+blinkbitcoinbot@users.noreply.github.com" \
  && git config --global user.name "CI blinkbitcoinbot"

# Explicit system trust bootstraps pip's separately bundled CA update.
# pip 26.3 vendors certifi 2026.10.23; both drop the removed eMudhra roots.
RUN python -m pip install --cert /etc/ssl/certs/ca-certificates.crt --upgrade pip==26.3 certifi==2026.10.23 \
  && python -m pip install --upgrade bump2version \
  && python -c 'import certifi, pip._vendor.certifi as vendored; \
removed = ("emSign Root CA - C1", "emSign ECC Root CA - C3", "emSign Root CA - G3", "emSign ECC Root CA - G3"); \
bundles = {"certifi": certifi.where(), "pip": vendored.where()}; \
found = [(name, label) for name, path in bundles.items() for label in removed if f"# Label: \"{label}\"" in open(path).read()]; \
assert not found, f"removed eMudhra roots still trusted: {found}"; \
print("certifi and pip bundles exclude removed eMudhra roots")'

ENV GH_CLI_VERSION 2.23.0
RUN mkdir ghcli && cd ghcli \
  && wget https://github.com/cli/cli/releases/download/v${GH_CLI_VERSION}/gh_${GH_CLI_VERSION}_linux_386.tar.gz -O ghcli.tar.gz \
  && tar --strip-components=1 -xf ghcli.tar.gz \
  && mv bin/gh /usr/local/bin && cd ../ && rm -rf ./ghcli

RUN wget https://raw.githubusercontent.com/Ariel-Rodriguez/sh-semversion-2/main/semver2.sh \
  && chmod +x semver2.sh && mv semver2.sh /usr/local/bin/semver-compare

ENV GHTOKEN_VERSION 2.0.1
RUN wget -O ghtoken \
  https://github.com/Link-/gh-token/releases/download/v2.0.1/linux-amd64 && \
  echo "f76e8cb35f0b04b59073a486cc952e50fa9f1c930a25619ea9abcf44a13165c4  ghtoken" | \
  shasum -c - && \
  chmod u+x ./ghtoken && \
  mv ./ghtoken /usr/local/bin/ghtoken

RUN wget https://github.com/mike-engel/jwt-cli/releases/download/4.0.0/jwt-linux.tar.gz \
  && echo "6b0740c3f4c7134a0cbcf802b95b033bd2246d592ad16aa2ee2d80e5b289b4d6  jwt-linux.tar.gz" > jwt-linux.sha256 \
  && shasum --check --status ./jwt-linux.sha256 \
  && tar -xzf jwt-linux.tar.gz \
  && mv jwt /usr/local/bin/jwt

RUN set -eu; work=$(mktemp -d); \
  trap 'rm -rf "$work"' EXIT; \
  install_tool() { \
      name=$1 repo=$2 version=$3 digest=$4; \
      target=/usr/local/bin/$name; \
      curl -o "$work/$name" -fsSL --proto '=https' --retry 3 --max-time 180 "https://github.com/carvel-dev/$repo/releases/download/v$version/$name-linux-amd64"; \
      printf '%s  %s\n' "$digest" "$work/$name" | sha256sum --check -; \
      install -m 0755 "$work/$name" "$target"; \
      actual=$("$target" version); \
      expected="$name version $version"; \
      if [ "$name" = kwt ]; then expected="Client Version: $version"; fi; \
      printf '%s\n' "$actual"; \
      test "$actual" = "$expected"; \
  }; \
  install_tool ytt ytt 0.56.0 b6dd3ed8774c98e17f0e6d5d50486ab796b455d4068cc2dde761e78694303300; \
  install_tool imgpkg imgpkg 0.49.2 1fbc3429cffadd8f8ee0fda85434890778100f69544cfa40152ccde35ed16a0e; \
  install_tool kbld kbld 0.50.0 5f3eae9bb1e15f745d9e5a1a3b422bcc3aff265f0b178392c2de617a5bbc02ea; \
  install_tool kapp kapp 0.66.3 b115e720875b6cb660922bfc7b5f29cc63a70e2847b457d0c8c7dc435130d1eb; \
  install_tool kwt kwt 0.0.8 1022483a8b59fe238e782a9138f1fee6ca61ecf7ccd1e5f0d98e95c56df94d87; \
  install_tool vendir vendir 0.47.0 9d1099f48f04882a716934178bb9ba8f2373c96b0bea536540106757bc4081e3; \
  install_tool kctrl kapp-controller 0.61.2 cd04c0bb61e227dca7689640d7b2462b78967fd293d421d750a6581a4d081684;

ENV CLOUDSDK_CORE_DISABLE_PROMPTS 1
ENV CLOUDSDK_CORE_CUSTOM_CA_CERTS_FILE /etc/ssl/certs/ca-certificates.crt
RUN curl -sSL https://sdk.cloud.google.com | bash
ENV PATH $PATH:/root/google-cloud-sdk/bin

RUN /usr/bin/python3 /usr/local/lib/ci-trust/verify.py verify
