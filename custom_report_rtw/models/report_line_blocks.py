def build_report_line_blocks(lines):
    # 改ページ単位: セクションは次の行と、メモは直前の行と同じブロックにする
    blocks = []
    for line in lines:
        joins_previous = blocks and (
            line.display_type == 'line_note' or blocks[-1][-1].display_type == 'line_section')
        if joins_previous:
            blocks[-1] += line
        else:
            blocks.append(line)
    return blocks
