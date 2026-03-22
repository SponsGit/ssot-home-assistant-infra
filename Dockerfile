FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt update && apt install -y \
    openssh-server \
    sudo \
    git \
    nodejs \
    npm \
    bubblewrap \
    ca-certificates \
    curl \
    less \
    nano \
    jq \
    rsync \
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

RUN chmod +x \
  /usr/local/bin/doctor \
  /usr/local/bin/refresh \
  /usr/local/bin/lint \
  /usr/local/bin/trace \
  /usr/local/bin/deploy-ha \
  /usr/local/bin/preflight
