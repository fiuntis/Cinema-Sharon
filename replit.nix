{ pkgs }:
{
  deps = with pkgs; [
    (python310.withPackages (ps: with ps; [ pip setuptools wheel ]))
    curl
    cacert
    bashInteractive
    git
  ];
}