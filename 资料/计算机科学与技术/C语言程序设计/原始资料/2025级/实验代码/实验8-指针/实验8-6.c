#include <stdio.h>
#include <string.h>

void getDigits(char *s1, char *s2);

int main()
{
	char s1[100];
	char s2[100];
	printf("Please input a string:\n");
	fgets(s1,100,stdin);
	s1[strcspn(s1, "\n")] = '\0';
	getDigits(s1,s2);
	printf("Numbers are:%s\n",s2);
	return 0;
}

void getDigits(char *s1, char *s2){
	char *p,*q;
	p=s1;
	q=s2;
	for(p=s1;*p != '\0';p++){
		if(*p>='0'&&*p<='9'){
			*q=*p;
			q++;
		}
	}
	*q='\0'; 
}
