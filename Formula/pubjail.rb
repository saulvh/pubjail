class Pubjail < Formula
  desc "Run flutter build and flutter run inside the macOS sandbox"
  homepage "https://github.com/saulvh/pubjail"
  url "https://github.com/saulvh/pubjail.git", tag: "v0.1.0", revision: "f47b9b1fec764b797fa62545173afc11c8a46e5b"
  version "0.1.0"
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
