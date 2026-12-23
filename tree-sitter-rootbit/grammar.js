// Rootbit is line oriented. Semantic constraints belong to the compiler.
module.exports = grammar({
  name: 'rootbit',
  extras: $ => [/[ \t\r]/, $.comment],
  word: $ => $.identifier,
  rules: {
    source_file: $ => seq(repeat(choice('\n', seq($._line, '\n'))), optional($._line)),
    comment: $ => token(seq('#', /[^\n]*/)),
    _line: $ => choice($.program, $.declaration, $.statement, $.assignment, $.call),
    program: $ => seq('program', field('name', $.identifier)),
    declaration: $ => seq(field('kind', choice('input','account','struct','type','enum','checked',
      'use','fn','pda','callee','error','let','var')), repeat1($._part)),
    statement: $ => choice('accept','else','done','end',
      seq(choice('if','for','case','match','return','require','ensures','prove','invariant'),repeat1($._part))),
    assignment: $ => seq($.path, '=', repeat1($._part)),
    path: $ => seq($.identifier, repeat(choice(seq('.', $.identifier), $.brackets))),
    call: $ => seq($.path, $.arguments),
    arguments: $ => seq('(',repeat($._part),')'),
    brackets: $ => seq('[',repeat($._part),']'),
    _part: $ => choice($.identifier, $.number, $.string, $.operator, $.arguments, $.brackets),
    operator: $ => choice('..','->','==','!=','<=','>=','<','>','=',':',',','.','+','-','*','/','%','&','|','!','^','~','?','@'),
    number: $ => /0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+/,
    string: $ => token(seq('"', repeat(choice(/[^"\\\n]/, /\\./)), '"')),
    identifier: $ => /[a-zA-Z_][a-zA-Z0-9_]*/
  }
});
