FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates \
       curl \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL \
       https://cli.github.com/packages/githubcli-archive-keyring.gpg \
       -o /etc/apt/keyrings/githubcli-archive-keyring.gpg \
    && chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
       > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
       openssh-server \
       sudo \
       git \
       gh \
       nodejs \
       npm \
       python3-pip \
       python3-venv \
       python3-yaml \
       postgresql-client \
       mosquitto-clients \
       shellcheck \
       yamllint \
       ripgrep \
       fd-find \
       bat \
       tree \
       htop \
       ncdu \
       wget \
       bubblewrap \
       less \
       nano \
       jq \
       rsync \
    && gh --version \
    && for command in \
         python3 pip pip3 \
         psql pg_dump pg_restore pg_isready \
         mosquitto_pub mosquitto_sub mosquitto_rr \
         shellcheck yamllint rg fdfind batcat tree htop ncdu wget; \
       do \
         command -v "$command" >/dev/null; \
       done \
    && python3 -c 'import yaml' \
    && python3 -m venv /tmp/ssot-image-venv-check \
    && rm -rf /tmp/ssot-image-venv-check \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /run/sshd /home/dev /ssot

RUN id -u dev >/dev/null 2>&1 || useradd -m -d /home/dev -s /bin/bash -u 1026 dev

RUN echo 'dev ALL=(ALL) ALL' > /etc/sudoers.d/dev \
    && chmod 440 /etc/sudoers.d/dev
RUN echo "dev:dev" | chpasswd

RUN chmod u+s /usr/bin/bwrap

RUN mkdir -p /home/dev/.npm-global /home/dev/.ssh \
    && chown -R dev:dev /home/dev \
    && chmod 700 /home/dev/.ssh

RUN npm config --global set prefix /home/dev/.npm-global

RUN printf '\nexport PATH=$HOME/.npm-global/bin:$PATH\n' >> /home/dev/.bashrc \
    && chown dev:dev /home/dev/.bashrc

EXPOSE 22

CMD ["/usr/sbin/sshd", "-D"]

COPY wrappers/doctor /usr/local/bin/doctor
COPY wrappers/refresh /usr/local/bin/refresh
COPY wrappers/lint /usr/local/bin/lint
COPY wrappers/trace /usr/local/bin/trace
COPY wrappers/deploy-ha /usr/local/bin/deploy-ha
COPY wrappers/preflight /usr/local/bin/preflight

RUN chmod 0755 \
  /usr/local/bin/doctor \
  /usr/local/bin/refresh \
  /usr/local/bin/lint \
  /usr/local/bin/trace \
  /usr/local/bin/deploy-ha \
  /usr/local/bin/preflight
