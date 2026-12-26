#include <stdio.h>
#include <string.h>

void swap(char *s1, char *s2);

int main()
{
	char s1[100],s2[100],s3[100];
	printf("请输入三个单词：\n");
	scanf("%s %s %s",s1,s2,s3);
	if(strcmp(s1,s2)>0){
		swap(s1,s2);
	}
	if(strcmp(s1,s3)>0){
		swap(s1,s3);
	}
	if(strcmp(s2,s3)>0){
		swap(s2,s3);
	}
	printf("从小到大为：\n");
	printf("%s %s %s",s1,s2,s3);
	return 0;
}

void swap(char *s1, char *s2){
	char string[100];
	strcpy(string,s1);
	strcpy(s1,s2);
	strcpy(s2,string);
}
