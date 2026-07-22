"""Simplify an EML expression and render it in three formats."""

from eml2math import parse, simplify, to_latex, to_text, to_unicode

expression = simplify(parse("eml(x, exp(y)) + 0"))
print(to_text(expression))
print(to_unicode(expression))
print(to_latex(expression))
