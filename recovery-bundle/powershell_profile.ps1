function sshc {
    & "$HOME\ssh\ssh.exe" @args
}

function nas {
    & "$HOME\ssh\ssh.exe" Koen@192.168.10.10
}

function devcontainer {
    & "$HOME\ssh\ssh.exe" dev@192.168.10.10 -p 2222
}
