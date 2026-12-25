class Pubjail < Formula
  desc "Run flutter build and flutter run inside the macOS sandbox"
  homepage "https://github.com/saulvh/pubjail"
  url "https://github.com/saulvh/pubjail.git", tag: "v0.8.2", revision: "f2f05d745eabe4a9ee98438bbb640c166ad86dc5"
  version "0.8.2"
  license "MIT"
  head "https://github.com/saulvh/pubjail.git", branch: "main"

  depends_on :macos

  def install
    libexec.install "bin", "lib", "allow.txt"
    bin.install_symlink libexec/"bin/pubjail"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/pubjail --version")
  end
end
